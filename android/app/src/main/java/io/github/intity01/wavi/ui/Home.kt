package io.github.intity01.wavi.ui

import android.content.ClipboardManager
import android.content.Context
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.findLink

@Composable
fun Home(desk: Desk, flow: AddFlow) {
    val words = LocalWords.current
    val rows by desk.app.items.all.collectAsState()
    var typed by rememberSaveable { mutableStateOf("") }
    var only by rememberSaveable { mutableStateOf<Kind?>(null) }
    val link = findLink(typed)
    val search = if (link == null) typed.trim() else ""
    val seen = rows.filter { (only == null || it.kind == only) && "${it.title} ${it.by}".contains(search, ignoreCase = true) }
    Column(Modifier.fillMaxSize()) {
        Row(Modifier.padding(start = 20.dp, end = 8.dp, top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("Wavi", Modifier.weight(1f), fontSize = 26.sp, fontWeight = FontWeight.Bold)
            IconAct(Icons.settings, words.settings) { desk.go(Page.Settings) }
        }
        if (rows.isEmpty()) Empty(Modifier.weight(1f)) { desk.panel = Panel.Sites } else {
            Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp).selectableGroup(), Arrangement.spacedBy(8.dp)) {
                Pick(words.all, only == null) { only = null }
                Pick(words.sound, only == Kind.SOUND) { only = Kind.SOUND }
                Pick(words.video, only == Kind.VIDEO) { only = Kind.VIDEO }
            }
            if (seen.isEmpty()) Text(words.none, Modifier.weight(1f).padding(20.dp), color = colors.onSurfaceVariant) else Rows(seen, desk, Modifier.weight(1f))
        }
        Dock(typed, { typed = it }, link, searching = search.isNotEmpty(), desk) {
            typed = ""
            flow.read(it)
        }
    }
}

@Composable
private fun Rows(rows: List<Item>, desk: Desk, modifier: Modifier) {
    val waits by desk.app.downloads.waitsForWifi.collectAsState()
    LazyColumn(modifier.fillMaxWidth(), contentPadding = PaddingValues(bottom = 12.dp)) {
        items(rows, key = { it.id }) { ClipRow(it, waits, desk) }
    }
}

@Composable
private fun Empty(modifier: Modifier, onSites: () -> Unit) {
    val words = LocalWords.current
    Box(modifier.fillMaxWidth(), Alignment.Center) {
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(32.dp), Arrangement.spacedBy(10.dp), Alignment.CenterHorizontally,
        ) {
            Wavi(Pose.IDLE, Modifier.size(150.dp))
            Text(words.emptyTitle, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            Text(words.emptyBody, Modifier.widthIn(max = 360.dp), color = colors.onSurfaceVariant, textAlign = TextAlign.Center)
            WordButton(words.whichSites, onClick = onSites)
        }
    }
}

/** The one field: a link goes on, other words search the list. */
@Composable
private fun Dock(typed: String, onType: (String) -> Unit, link: String?, searching: Boolean, desk: Desk, onLink: (String) -> Unit) {
    val words = LocalWords.current
    val context = LocalContext.current
    val focus = LocalFocusManager.current
    val go = { found: String ->
        focus.clearFocus()
        onLink(found)
    }
    Column {
        HorizontalDivider(color = colors.outlineVariant)
        Row(Modifier.padding(horizontal = 12.dp, vertical = 10.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            OutlinedTextField(
                typed, onType, Modifier.weight(1f), singleLine = true, shape = RoundedCornerShape(28.dp),
                placeholder = { Text(words.field, maxLines = 1) },
                trailingIcon = if (typed.isEmpty()) null else ({ IconAct(Icons.close, words.clear) { onType("") } }),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = if (link != null) ImeAction.Go else ImeAction.Done),
                keyboardActions = KeyboardActions(onGo = { link?.let(go) }, onDone = { focus.clearFocus() }),
            )
            if (!searching) MainButton(if (link != null) words.next else words.paste) {
                (link ?: copiedLink(context))?.let(go) ?: desk.tell(words.noLink)
            }
        }
    }
}

/** Read only when Paste is tapped. */
private fun copiedLink(context: Context): String? {
    val clip = context.getSystemService(ClipboardManager::class.java).primaryClip ?: return null
    return if (clip.itemCount == 0) null else findLink(clip.getItemAt(0).coerceToText(context).toString())
}
