package io.github.intity01.wavi.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Stage

private val SITES = listOf("YouTube", "Instagram", "Facebook", "TikTok", "SoundCloud", "Pinterest", "Vimeo", "Bandcamp")

@Composable
fun Panels(desk: Desk) {
    val rows by desk.app.items.all.collectAsState()
    val close = { desk.panel = null }
    when (val panel = desk.panel) {
        null -> Unit
        Panel.Sites -> Sheet(close) { Sites(close) }
        is Panel.Menu -> rows.firstOrNull { it.id == panel.id }?.let { Sheet(close) { Menu(it, desk) } }
        is Panel.Edit -> rows.firstOrNull { it.id == panel.id }?.let { Sheet(close) { Edit(it, desk) } }
    }
}

@Composable
private fun Menu(item: Item, desk: Desk) = Column(Modifier.verticalScroll(rememberScrollState())) {
    val words = LocalWords.current
    val context = LocalContext.current
    val waits by desk.app.downloads.waitsForWifi.collectAsState()
    Text(item.title, fontSize = 17.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
    Text(stateLine(item, waits, words), Modifier.padding(bottom = 8.dp), color = colors.onSurfaceVariant, fontSize = 14.sp)
    if (item.stage == Stage.OK) {
        Act(Icons.play, words.open) { desk.open(item.id) }
        Act(Icons.share, words.share) {
            desk.panel = null
            if (!share(context, item, desk.app.library)) desk.tell(words.fileGone)
        }
        Act(Icons.edit, words.edit) { desk.panel = Panel.Edit(item.id) }
    }
    if (item.busy) Act(Icons.stop, words.stop) {
        desk.panel = null
        desk.app.downloads.stop(item.id)
    }
    if (item.stage == Stage.STOP) Act(Icons.again, words.resume) { desk.again(item) }
    if (item.stage == Stage.FAIL) Act(Icons.again, if (canSignIn(item.link, item.why)) words.signIn else words.retry) { desk.again(item) }
    Act(Icons.remove, words.remove) { desk.remove(item) }
    if (item.stage == Stage.OK) Act(Icons.bin, words.delete, color = colors.error) { desk.askDelete(item) }
}

@Composable
private fun Edit(item: Item, desk: Desk) = Column(Modifier.verticalScroll(rememberScrollState()), Arrangement.spacedBy(12.dp)) {
    val words = LocalWords.current
    var title by remember { mutableStateOf(item.title) }
    var by by remember { mutableStateOf(item.by) }
    Text(words.edit, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
    Field(words.name, title) { title = it }
    Field(words.artist, by) { by = it }
    MainButton(words.save, Modifier.fillMaxWidth(), enabled = title.isNotBlank()) { desk.rename(item, title.trim(), by.trim()) }
}

@Composable
private fun Field(name: String, text: String, onType: (String) -> Unit) =
    OutlinedTextField(text, onType, Modifier.fillMaxWidth(), label = { Text(name) }, singleLine = true, shape = RoundedCornerShape(16.dp))

@Composable
private fun Sites(onClose: () -> Unit) = Column(Modifier.verticalScroll(rememberScrollState())) {
    val words = LocalWords.current
    Text(words.sitesTitle, Modifier.padding(bottom = 8.dp), fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
    for (pair in SITES.chunked(2)) Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        for (site in pair) Column(Modifier.weight(1f)) {
            Text(site, Modifier.padding(vertical = 12.dp))
            HorizontalDivider(color = colors.outlineVariant)
        }
    }
    Text(words.sitesMore, Modifier.padding(vertical = 16.dp), color = colors.onSurfaceVariant)
    QuietButton(words.close, Modifier.fillMaxWidth(), onClick = onClose)
}
