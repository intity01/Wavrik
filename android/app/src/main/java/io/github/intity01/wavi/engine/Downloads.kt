package io.github.intity01.wavi.engine

import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import io.github.intity01.wavi.WaviApp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.Stage
import io.github.intity01.wavi.core.Why
import io.github.intity01.wavi.core.clipTitle
import io.github.intity01.wavi.core.linesOf
import io.github.intity01.wavi.core.makerOf
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import java.io.File
import java.util.concurrent.ConcurrentHashMap

private const val AT_ONCE = 2

/** Runs the queue: two clips at a time, oldest first, and nothing over mobile data unless allowed. */
class Downloads(private val app: WaviApp) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val running = ConcurrentHashMap.newKeySet<Long>()
    private val network = app.getSystemService(ConnectivityManager::class.java)
    private val waiting = MutableStateFlow(false)

    /** True when clips are queued but the phone is not on Wi-Fi. */
    val waitsForWifi: StateFlow<Boolean> = waiting
    val finished = MutableSharedFlow<Item>(extraBufferCapacity = 8)

    init {
        network.registerDefaultNetworkCallback(object : ConnectivityManager.NetworkCallback() {
            override fun onCapabilitiesChanged(network: Network, capabilities: NetworkCapabilities) = pump()
            override fun onLost(network: Network) = pump()
        })
        scope.launch { sweep() }
    }

    fun start(items: List<Item>) {
        app.items.add(items)
        pump()
    }

    fun resume(id: Long) {
        app.items.change(id) { it.copy(stage = if (it.source.isEmpty()) Stage.QUEUE else Stage.WORK, why = Why.NONE, left = 0) }
        pump()
    }

    fun stop(id: Long) {
        app.items.change(id) { if (it.busy) it.copy(stage = Stage.STOP) else it }
        scope.launch {
            app.engine.stop(id.toString())
            app.maker.stop(id)
        }
    }

    fun stopAll() = app.items.all.value.filter { it.busy }.forEach { stop(it.id) }

    /** Throws away what rows that are gone left behind. */
    private fun sweep() {
        val rows = app.items.all.value
        val kept = rows.map { it.id.toString() }.toSet()
        File(app.filesDir, "work").listFiles { file -> file.name !in kept }?.forEach { it.deleteRecursively() }
        app.pictures.keepOnly(rows.map { it.picture })
    }

    /** Wi-Fi went away: loading rows go back in line, and keep what they already have. */
    private fun holdForWifi(rows: List<Item>) = rows.filter { it.stage == Stage.LOAD && it.id in running }.forEach { row ->
        app.items.change(row.id) { if (it.stage == Stage.LOAD) it.copy(stage = Stage.QUEUE) else it }
        scope.launch { app.engine.stop(row.id.toString()) }
    }

    fun pump() = synchronized(running) {
        if (!allowed()) holdForWifi(app.items.all.value)
        val rows = app.items.all.value
        val queue = rows.filter { it.stage == Stage.QUEUE && it.id !in running }.reversed()
        waiting.value = queue.isNotEmpty() && !allowed()
        val makes = rows.filter { it.stage == Stage.WORK && it.id !in running }.reversed()
        val next = makes + if (waiting.value) emptyList() else queue
        next.take((AT_ONCE - running.size).coerceAtLeast(0)).forEach(::begin)
        if (rows.any { it.busy }) DownloadService.start(app)
    }

    private fun begin(item: Item) {
        running += item.id
        if (item.stage == Stage.QUEUE) app.items.change(item.id) { if (it.stage == Stage.QUEUE) it.copy(stage = Stage.LOAD) else it }
        scope.launch {
            val result = runCatching { if (item.stage == Stage.WORK) make(item) else load(item) }
            running -= item.id
            if (app.items.find(item.id) == null) folderOf(item.id).deleteRecursively()
            result.onFailure { fail(item.id, it) }
            pump()
        }
    }

    private fun load(item: Item) {
        val folder = folderOf(item.id)
        val loaded = app.engine.load(item, folder) { bar ->
            if (app.items.find(item.id)?.stage != Stage.LOAD) app.engine.stop(item.id.toString())
            app.items.progress(item.id, maxOf(bar.percent, app.items.find(item.id)?.percent ?: 0f), bar.left)
        }
        if (isStopped(item.id)) throw Stopped()
        val title = if (item.place > 0) item.title else clipTitle(loaded.info).ifEmpty { item.title }
        val named = if (title == loaded.info.optString("title")) loaded.file else app.maker.nameInside(item.id, loaded.file, title)
        val address = app.library.publish(named, title, item.kind)
        folder.deleteRecursively()
        val seconds = loaded.info.optDouble("duration", 0.0).toInt().takeIf { it > 0 } ?: item.seconds
        val lines = linesOf(loaded.info)
        val format = if (item.kind == Kind.VIDEO && lines > 0) "${lines}p" else item.format
        done(item.id) { it.copy(title = title, format = format, by = it.by.ifEmpty { makerOf(loaded.info) }, seconds = seconds, file = address) }
    }

    private fun make(item: Item) {
        val address = app.maker.remake(item) { app.items.progress(item.id, it, 0) }
        if (isStopped(item.id)) {
            app.library.delete(address)
            throw Stopped()
        }
        done(item.id) { it.copy(file = address) }
    }

    private fun done(id: Long, edit: (Item) -> Item) {
        app.items.change(id) { edit(it).copy(stage = Stage.OK, why = Why.NONE, percent = 100f, left = 0) }
        app.items.find(id)?.let(finished::tryEmit)
    }

    private fun fail(id: Long, error: Throwable) {
        val stage = app.items.find(id)?.stage
        if (error is Stopped || (stage != Stage.LOAD && stage != Stage.WORK)) return
        val space = app.filesDir.usableSpace < 50L * 1024 * 1024
        val why = (error as? LoadFailed)?.why ?: if (space) Why.SPACE else Why.OTHER
        app.items.change(id) { it.copy(stage = Stage.FAIL, why = why, left = 0) }
    }

    private fun isStopped(id: Long) = app.items.find(id)?.stage.let { it == null || it == Stage.STOP }

    private fun allowed(): Boolean {
        if (!app.settings.choices.value.wifiOnly) return true
        val now = network.getNetworkCapabilities(network.activeNetwork) ?: return false
        return now.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
    }

    private fun folderOf(id: Long) = File(app.filesDir, "work/$id")
}
