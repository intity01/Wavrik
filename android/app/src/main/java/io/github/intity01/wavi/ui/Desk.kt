package io.github.intity01.wavi.ui

import android.app.Application
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import io.github.intity01.wavi.WaviApp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.SignInSite
import io.github.intity01.wavi.core.Stage
import io.github.intity01.wavi.core.signInSite
import io.github.intity01.wavi.core.toneText
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

sealed interface Page {
    data object Home : Page
    data object Settings : Page
    data class File(val id: Long) : Page
    data class Tool(val id: Long) : Page
    /** [id] is the row waiting for the sign-in; 0 when it is a link that is not in the list yet. */
    data class SignIn(val site: SignInSite, val link: String, val id: Long) : Page
}

sealed interface Panel {
    data class Menu(val id: Long) : Panel
    data class Edit(val id: Long) : Panel
    data object Sites : Panel
}

class Question(val title: String, val body: String, val yes: String, val run: () -> Unit)

class Note(val text: String, val wavi: Boolean = false, val act: String = "", val run: () -> Unit = {})

/** What is on the main screen, and what its buttons do. */
class Desk(application: Application) : AndroidViewModel(application) {
    val app = application as WaviApp
    private val words get() = wordsFor(app.settings.choices.value.thai)
    var pages by mutableStateOf(listOf<Page>(Page.Home))
        private set
    var panel by mutableStateOf<Panel?>(null)
    var question by mutableStateOf<Question?>(null)
    var note by mutableStateOf<Note?>(null)

    init {
        viewModelScope.launch {
            app.downloads.finished.collect { item -> note = Note(words.done(item.title), wavi = true, act = words.open) { open(item.id) } }
        }
    }

    fun go(page: Page) {
        panel = null
        note = null
        pages = pages + page
    }

    fun back() {
        if (pages.size > 1) pages = pages.dropLast(1)
    }

    fun home() {
        pages = listOf(Page.Home)
    }

    fun tell(text: String) {
        note = Note(text)
    }

    fun open(id: Long) {
        home()
        go(Page.File(id))
    }

    /** The button on a stopped or failed row. */
    fun again(item: Item) {
        panel = null
        if (canSignIn(item.link, item.why)) go(Page.SignIn(signInSite(item.link)!!, item.link, item.id)) else app.downloads.resume(item.id)
    }

    fun signIn(link: String) {
        signInSite(link)?.let { go(Page.SignIn(it, link, 0)) }
    }

    fun signedIn(page: Page.SignIn) {
        app.signIns.remember(page.site)
        back()
        if (page.id != 0L) app.downloads.resume(page.id)
    }

    fun askSignOut(site: SignInSite) {
        question = Question(words.askSignOut(site.name), words.askSignOutBody, words.signOut) { app.signIns.signOut(site) }
    }

    fun remove(item: Item) {
        val place = app.items.all.value.indexOfFirst { it.id == item.id }
        app.downloads.stop(item.id)
        app.items.remove(item.id)
        leave()
        val kept = if (item.busy) item.copy(stage = Stage.STOP) else item
        note = Note(if (item.stage == Stage.OK) words.removed else words.removedPart, act = words.undo) { app.items.putBack(kept, place) }
    }

    fun askDelete(item: Item) {
        panel = null
        question = Question(words.askDelete, words.askDeleteBody, words.delete) { delete(item) }
    }

    private fun delete(item: Item) = work({ app.library.delete(item.file) }) { gone ->
        if (gone) {
            app.items.remove(item.id)
            leave()
        }
        tell(if (gone) words.deleted else words.notDeleted)
    }

    private fun leave() {
        panel = null
        home()
    }

    fun saveCopy(item: Item, to: Uri) = work({ runCatching { app.library.copy(item.file, to) }.isSuccess }) { tell(if (it) words.savedCopy else words.notSaved) }

    fun rename(item: Item, title: String, by: String) {
        panel = null
        if (item.stage != Stage.OK) return app.items.change(item.id) { it.copy(title = title, by = by) }
        work({ runCatching { app.maker.rename(item, title, by) }.getOrNull() }) { file ->
            if (file != null) app.items.change(item.id) { it.copy(title = title, by = by, file = file) }
            tell(if (file != null) words.saved else words.notSaved)
        }
    }

    fun make(item: Item, tone: Int, speed: Int) {
        val change = listOf(if (tone != 0) toneText(tone) else "", if (speed != 100) "$speed%" else "").filter { it.isNotEmpty() }
        val row = item.copy(
            id = app.items.newId(), title = "${item.title} (${change.joinToString(", ")})", kind = Kind.SOUND, seconds = item.seconds * 100 / speed,
            stage = Stage.WORK, percent = 0f, file = "", source = item.file, tone = tone, speed = speed,
        )
        home()
        app.downloads.start(listOf(row))
    }

    private fun <T> work(job: () -> T, then: (T) -> Unit) = viewModelScope.launch { then(withContext(Dispatchers.IO) { job() }) }
}
