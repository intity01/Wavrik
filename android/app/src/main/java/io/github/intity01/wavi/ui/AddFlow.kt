package io.github.intity01.wavi.ui

import android.app.Application
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import io.github.intity01.wavi.WaviApp
import io.github.intity01.wavi.core.Clip
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.SOUND_FORMATS
import io.github.intity01.wavi.core.Why
import io.github.intity01.wavi.core.signInSite
import io.github.intity01.wavi.core.videoFormats
import io.github.intity01.wavi.engine.LoadFailed
import io.github.intity01.wavi.engine.Stopped
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface Adding {
    data object Hidden : Adding
    data class Reading(val link: String) : Adding
    data class Failed(val link: String, val why: Why) : Adding
    data class Ready(val clip: Clip, val kind: Kind, val format: String, val picked: Set<Int>) : Adding
}

/** From a link to rows in the list. The main screen and the share screen both use it. */
class AddFlow(application: Application) : AndroidViewModel(application) {
    private val app = application as WaviApp
    private var turn = 0
    var state by mutableStateOf<Adding>(Adding.Hidden)
        private set

    fun read(link: String) {
        close()
        val mine = turn
        state = Adding.Reading(link)
        viewModelScope.launch {
            val next = withContext(Dispatchers.IO) { ask(link, "read-$mine") }
            if (mine == turn && next != null) state = next
        }
    }

    private fun ask(link: String, id: String): Adding? = try {
        choiceFor(app.engine.read(link, id))
    } catch (_: Stopped) {
        null
    } catch (error: LoadFailed) {
        Adding.Failed(link, error.why)
    } catch (_: Exception) {
        Adding.Failed(link, Why.OTHER)
    }

    private fun choiceFor(clip: Clip): Adding.Ready {
        val kind = if (clip.soundOnly) Kind.SOUND else app.settings.choices.value.saveAs
        return Adding.Ready(clip, kind, formatsOf(kind, clip).first(), clip.songs.indices.toSet())
    }

    /** Opens the sheet on a clip that is already read. The screen tests use it. */
    internal fun show(clip: Clip) {
        state = choiceFor(clip)
    }

    internal fun showFailure(link: String, why: Why) {
        state = Adding.Failed(link, why)
    }

    fun pick(kind: Kind) = ready { it.copy(kind = kind, format = formatsOf(kind, it.clip).first()) }

    fun pick(format: String) = ready { it.copy(format = format) }

    fun flip(song: Int) = ready { it.copy(picked = if (song in it.picked) it.picked - song else it.picked + song) }

    private fun ready(edit: (Adding.Ready) -> Adding.Ready) {
        (state as? Adding.Ready)?.let { state = edit(it) }
    }

    fun close() {
        val reading = state is Adding.Reading
        val old = "read-$turn"
        turn++
        state = Adding.Hidden
        if (reading) viewModelScope.launch(Dispatchers.IO) { app.engine.stop(old) }
    }

    /** Puts the choice in the list and returns how many rows it made. */
    fun download(): Int {
        val now = state as? Adding.Ready ?: return 0
        val rows = rowsOf(now)
        if (!now.clip.soundOnly) app.settings.change { it.copy(saveAs = now.kind) }
        app.downloads.start(rows.reversed())
        close()
        return rows.size
    }

    private fun rowsOf(now: Adding.Ready): List<Item> {
        val clip = now.clip
        val whole = Item(0, clip.link, clip.title, clip.by, clip.site, now.kind, now.format, clip.seconds, picture = clip.picture)
        if (clip.songs.isEmpty()) return listOf(whole.copy(id = app.items.newId()))
        return clip.songs.filterIndexed { n, _ -> n in now.picked }.map {
            whole.copy(
                id = app.items.newId(), link = it.link, title = it.title, by = it.by, seconds = it.seconds,
                picture = it.picture.ifEmpty { clip.picture }, place = it.place,
            )
        }
    }
}

fun formatsOf(kind: Kind, clip: Clip) = if (kind == Kind.SOUND) SOUND_FORMATS else videoFormats(clip.lines)

/** True when signing in can help and Wavi knows the site's sign-in page. */
fun canSignIn(link: String, why: Why) = why == Why.SIGN_IN && signInSite(link) != null
