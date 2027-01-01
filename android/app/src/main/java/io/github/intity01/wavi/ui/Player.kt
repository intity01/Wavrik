package io.github.intity01.wavi.ui

import android.content.Context
import android.content.Intent
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.core.net.toUri
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.data.Library
import kotlinx.coroutines.delay

/** Plays one file while its page is open. */
class Playing(val player: ExoPlayer, expected: Long) {
    var on by mutableStateOf(false)
    var position by mutableLongStateOf(0L)
    var length by mutableLongStateOf(expected)
    var broken by mutableStateOf(false)

    fun toggle() {
        if (player.isPlaying) return player.pause()
        if (player.playbackState == Player.STATE_ENDED) player.seekTo(0)
        player.play()
    }

    fun seek(to: Long) {
        player.seekTo(to)
        position = to
    }

    fun look() {
        position = player.currentPosition.coerceAtLeast(0)
        length = player.duration.takeIf { it > 0 } ?: length
    }
}

@Composable
fun rememberPlaying(address: String, seconds: Int): Playing {
    val context = LocalContext.current
    val playing = remember(address) { Playing(open(context, address), seconds * 1000L) }
    DisposableEffect(playing) {
        val listener = object : Player.Listener {
            override fun onIsPlayingChanged(isPlaying: Boolean) {
                playing.on = isPlaying
                playing.look()
            }
            override fun onPlaybackStateChanged(playbackState: Int) = playing.look()
            override fun onPlayerError(error: PlaybackException) { playing.broken = true }
        }
        playing.player.addListener(listener)
        playing.player.prepare()
        onDispose { playing.player.release() }
    }
    LaunchedEffect(playing, playing.on) {
        while (playing.on) {
            playing.look()
            delay(250)
        }
    }
    LifecycleEventEffect(Lifecycle.Event.ON_STOP) { playing.player.pause() }
    return playing
}

private fun open(context: Context, address: String): ExoPlayer {
    val music = AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MUSIC).build()
    return ExoPlayer.Builder(context).setAudioAttributes(music, true).setHandleAudioBecomingNoisy(true).build()
        .apply { setMediaItem(MediaItem.fromUri(address.toUri())) }
}

/** Hands the file to another app. False when the file is gone. */
fun share(context: Context, item: Item, library: Library): Boolean {
    if (!library.exists(item.file)) return false
    val send = Intent(Intent.ACTION_SEND).setType(if (item.kind == Kind.SOUND) "audio/*" else "video/*")
        .putExtra(Intent.EXTRA_STREAM, item.file.toUri()).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    send.clipData = android.content.ClipData.newRawUri(null, item.file.toUri())
    context.startActivity(Intent.createChooser(send, null))
    return true
}
