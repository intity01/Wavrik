package io.github.intity01.wavi.engine

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.IBinder
import io.github.intity01.wavi.MainActivity
import io.github.intity01.wavi.R
import io.github.intity01.wavi.WaviApp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Stage
import io.github.intity01.wavi.ui.wordsFor
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private const val CHANNEL = "progress"
private const val ID = 1

/** Keeps downloads going while another app is open, and shows how far they are. */
class DownloadService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val app get() = application as WaviApp
    private var watching = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        try {
            startForeground(ID, note(app.items.all.value), ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC)
        } catch (_: IllegalStateException) { // The six hours of today are used up.
            stopSelf()
            return START_NOT_STICKY
        }
        if (!watching) watch()
        return START_NOT_STICKY
    }

    private fun watch() {
        watching = true
        scope.launch {
            app.items.all.collect { rows ->
                if (rows.none { it.busy }) return@collect stopSelf()
                getSystemService(NotificationManager::class.java).notify(ID, note(rows))
                delay(700) // Android drops notifications that change too often.
            }
        }
    }

    /** Android gives this kind of work six hours a day. Stopped clips can be resumed. */
    override fun onTimeout(startId: Int, fgsType: Int) {
        app.downloads.stopAll()
        stopSelf()
    }

    override fun onDestroy() = scope.cancel()

    private fun note(rows: List<Item>): Notification {
        val words = wordsFor(app.settings.choices.value.thai)
        val busy = rows.filter { it.busy }
        val lead = busy.lastOrNull { it.stage != Stage.QUEUE } ?: busy.lastOrNull()
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val line = when {
            lead == null -> ""
            busy.size > 1 -> words.noteMany(busy.size)
            lead.stage == Stage.QUEUE -> if (app.downloads.waitsForWifi.value) words.waitWifi else words.queue
            else -> "${lead.percent.toInt()}%"
        }
        channel(words.noteChannel)
        return Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_note).setContentTitle(lead?.title ?: words.queue)
            .setContentText(line).setContentIntent(open).setOnlyAlertOnce(true).setOngoing(true)
            .setProgress(100, lead?.percent?.toInt() ?: 0, lead == null || lead.stage == Stage.QUEUE).build()
    }

    private fun channel(name: String) = getSystemService(NotificationManager::class.java)
        .createNotificationChannel(NotificationChannel(CHANNEL, name, NotificationManager.IMPORTANCE_LOW))

    companion object {
        /** Android refuses this when Wavi is not on screen. The queue then goes on when Wavi is opened again. */
        fun start(context: Context) {
            runCatching { context.startForegroundService(Intent(context, DownloadService::class.java)) }
        }
    }
}
