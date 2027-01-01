package io.github.intity01.wavi.engine

import android.content.Context
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLException
import com.yausername.youtubedl_android.YoutubeDLRequest
import io.github.intity01.wavi.BuildConfig
import io.github.intity01.wavi.core.Clip
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.Progress
import io.github.intity01.wavi.core.Why
import io.github.intity01.wavi.core.causeOf
import io.github.intity01.wavi.core.isWorthAnotherWay
import io.github.intity01.wavi.core.isYouTube
import io.github.intity01.wavi.core.readClip
import org.json.JSONObject
import java.io.File

class LoadFailed(val why: Why) : Exception(why.name)

class Stopped : Exception()

class Loaded(val file: File, val info: JSONObject)

/** The only place that talks to yt-dlp. Every call blocks, so callers stay off the main thread. */
class Engine(private val context: Context, private val signIns: SignIns) {
    private var ready = false
    private val readings = Readings(File(context.noBackupFilesDir, "read"))

    /** Unpacks Python and FFmpeg the first time. This takes a few seconds once. */
    @Synchronized
    fun prepare() {
        if (ready) return
        val notes = context.getSharedPreferences("engine", Context.MODE_PRIVATE)
        if (notes.getString("version", "") != BuildConfig.ENGINE) {
            File(context.noBackupFilesDir, "${YoutubeDL.baseName}/${YoutubeDL.ytdlpDirName}").deleteRecursively()
        }
        try {
            YoutubeDL.init(context)
            FFmpeg.init(context)
        } catch (error: YoutubeDLException) {
            throw LoadFailed(if (context.filesDir.usableSpace < 300L * 1024 * 1024) Why.SPACE else Why.OTHER)
        }
        notes.edit().putString("version", BuildConfig.ENGINE).apply()
        ready = true
    }

    fun read(link: String, id: String): Clip = quickFirst(link) { quick -> read(link, id, quick) }

    /**
     * YouTube's usual answer comes with a puzzle that takes a phone about 16 seconds. Its answer to a headset has no
     * puzzle and the same picture sizes, so that one is asked for first. The usual way stays for clips it refuses.
     */
    internal fun <T> quickFirst(link: String, ask: (Boolean) -> T): T {
        if (isYouTube(link)) try {
            return ask(true)
        } catch (error: LoadFailed) {
            if (!isWorthAnotherWay(error.why)) throw error
        }
        return ask(false)
    }

    private fun read(link: String, id: String, quick: Boolean): Clip {
        val request = request(link, quick).addOption("--dump-single-json").addOption("--flat-playlist").addOption("--playlist-end", 100)
        val out = run(link, request, id, null)
        return runCatching {
            val json = out.trim().lines().last { it.startsWith("{") }
            // Answers to a signed-in reader can hold that reader's cookies, so they are never kept.
            readClip(link, json).also { if (!signIns.has(link)) readings.keep(link, json) }
        }.getOrElse { throw LoadFailed(Why.NO_CLIP) }
    }

    fun load(item: Item, folder: File, onProgress: (Progress) -> Unit): Loaded {
        val known = if (item.place == 0 && !signIns.has(item.link)) readings.fresh(item.link) else null
        if (known != null) try {
            return load(item, folder, known, false, onProgress)
        } catch (_: LoadFailed) {
            // Its addresses may have run out. Ask the site again.
        } finally {
            known.delete()
        }
        return quickFirst(item.link) { quick -> load(item, folder, null, quick, onProgress) }
    }

    private fun load(item: Item, folder: File, known: File?, quick: Boolean, onProgress: (Progress) -> Unit): Loaded {
        folder.mkdirs()
        folder.listFiles { file -> file.name.endsWith(".info.json") }?.forEach { it.delete() }
        val bar = Progress(twoParts = item.kind == Kind.VIDEO)
        val request = request(item.link, quick).addOption("-o", "${folder.path}/clip.%(ext)s")
            .addOption("--newline").addOption("--continue").addOption("--no-mtime").addOption("--embed-metadata")
            .addOption("--write-info-json").addOption("--no-write-playlist-metafiles").addOption("--concurrent-fragments", 4)
        if (item.place > 0) request.addOption("--playlist-items", item.place)
        known?.let { request.addOption("--load-info-json", it.path) }
        choose(request, item)
        run(item.link, request, item.id.toString()) { if (bar.read(it)) onProgress(bar) }
        return finished(folder, item.kind)
    }

    /** Stops the program behind a read or a load. False when it has not started or is already over. */
    fun stop(id: String): Boolean = YoutubeDL.destroyProcessById(id)

    private fun choose(request: YoutubeDLRequest, item: Item) {
        if (item.kind == Kind.SOUND) {
            val wanted = item.format.lowercase()
            request.addOption("-f", "bestaudio[ext=$wanted]/bestaudio/best")
                .addOption("--extract-audio").addOption("--audio-format", wanted).addOption("--audio-quality", 0)
        } else {
            // H.264 and AAC come first: every phone plays them, and every chat app accepts them.
            request.addOption("-f", "bestvideo+bestaudio/best")
                .addOption("-S", "res:${item.format.removeSuffix("p")},vcodec:h264,acodec:aac").addOption("--merge-output-format", "mp4/mkv")
        }
    }

    private fun request(link: String, quick: Boolean): YoutubeDLRequest = YoutubeDLRequest(link)
        .apply { if (quick) addOption("--extractor-args", "youtube:player_client=visionos") }
        .addOption("--ignore-config").addOption("--no-playlist").addOption("--no-warnings").addOption("--socket-timeout", 30)
        .addOption("--retries", 5).addOption("--fragment-retries", 5).addOption("--abort-on-unavailable-fragments")
        .addOption("--cache-dir", File(context.cacheDir, "engine").path)
        .addOption("--js-runtimes", "quickjs:${context.applicationInfo.nativeLibraryDir}/libqjs.so")

    private fun run(link: String, request: YoutubeDLRequest, id: String, onLine: ((String) -> Unit)?): String {
        prepare()
        return signIns.withCookies(link) { cookies ->
            cookies?.let { request.addOption("--cookies", it.path) }
            try {
                YoutubeDL.execute(request, id, onLine?.let { told -> { _, _, line -> told(line) } }).out
            } catch (_: YoutubeDL.CanceledException) {
                throw Stopped()
            } catch (error: YoutubeDLException) {
                throw LoadFailed(causeOf(error.message.orEmpty()))
            }
        }
    }

    /** Done means a real file is there, not that the program said so. */
    private fun finished(folder: File, kind: Kind): Loaded {
        val endings = if (kind == Kind.SOUND) setOf("mp3", "m4a", "flac") else setOf("mp4", "mkv", "webm")
        val files = folder.listFiles().orEmpty()
        val file = files.filter { it.nameWithoutExtension == "clip" && it.extension in endings && it.length() > 0 }.maxByOrNull { it.length() }
            ?: throw LoadFailed(Why.OTHER)
        val note = files.firstOrNull { it.name.endsWith(".info.json") }
        return Loaded(file, runCatching { JSONObject(note!!.readText()) }.getOrDefault(JSONObject()))
    }
}
