package io.github.intity01.wavi.ui

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.data.Settings
import kotlinx.coroutines.delay

@Composable
fun Root(desk: Desk, flow: AddFlow) {
    val words = LocalWords.current
    val rows by desk.app.items.all.collectAsState()
    val askNotify = rememberAskNotify(desk.app.settings) {}
    Surface(Modifier.fillMaxSize(), color = colors.background, contentColor = colors.onBackground) {
        Box(Modifier.safeDrawingPadding()) {
            BackHandler(desk.pages.size > 1, desk::back)
            Shown(desk.pages.last(), rows, desk, flow)
            desk.note?.let { NoteBar(it, Modifier.align(Alignment.BottomCenter)) { if (desk.note === it) desk.note = null } }
        }
    }
    Panels(desk)
    AddSheet(flow, onSignIn = { link ->
        flow.close()
        desk.signIn(link)
    }) {
        val count = flow.download()
        desk.home()
        desk.tell(words.started(count))
        askNotify()
    }
    desk.question?.let { ask ->
        Ask(ask.title, ask.body, ask.yes, onNo = { desk.question = null }) {
            desk.question = null
            ask.run()
        }
    }
}

@Composable
private fun Shown(page: Page, rows: List<Item>, desk: Desk, flow: AddFlow) {
    @Composable
    fun of(id: Long, show: @Composable (Item) -> Unit) {
        val item = rows.firstOrNull { it.id == id }
        if (item != null) show(item) else LaunchedEffect(id) { desk.home() }
    }
    when (page) {
        Page.Home -> Home(desk, flow)
        Page.Settings -> SettingsPage(desk)
        is Page.File -> of(page.id) { FilePage(it, desk) }
        is Page.Tool -> of(page.id) { ToolPage(it, desk) }
        is Page.SignIn -> SignInPage(page, desk::back) {
            desk.signedIn(page)
            if (page.id == 0L) flow.read(page.link)
        }
    }
}

@Composable
private fun NoteBar(note: Note, modifier: Modifier, onGone: () -> Unit) {
    LaunchedEffect(note) {
        delay(if (note.act.isEmpty()) 3200 else 7000)
        onGone()
    }
    Surface(
        modifier.padding(start = 12.dp, end = 12.dp, bottom = 88.dp).fillMaxWidth().semantics { liveRegion = LiveRegionMode.Polite },
        RoundedCornerShape(12.dp), color = colors.inverseSurface, contentColor = colors.inverseOnSurface,
    ) {
        Row(Modifier.padding(start = 16.dp, end = 4.dp).heightIn(min = 52.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
            if (note.wavi) Wavi(Pose.DONE, Modifier.size(36.dp), ink = colors.inverseOnSurface, ribbon = colors.inversePrimary)
            Text(note.text, Modifier.weight(1f).padding(vertical = 10.dp), maxLines = 3, overflow = TextOverflow.Ellipsis)
            if (note.act.isNotEmpty()) TextButton({
                onGone()
                note.run()
            }, Modifier.heightIn(min = 48.dp)) { Text(note.act, color = colors.inversePrimary, fontWeight = FontWeight.SemiBold) }
        }
    }
}

/** Asks once to show progress outside Wavi. Downloads work the same after a no. */
@Composable
fun rememberAskNotify(settings: Settings, then: () -> Unit): () -> Unit {
    val context = LocalContext.current
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { then() }
    return {
        val needed = Build.VERSION.SDK_INT >= 33 && !settings.askedToNotify &&
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        if (needed) {
            settings.askedToNotify = true
            ask.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else then()
    }
}
