package io.github.intity01.wavi.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.media3.common.util.UnstableApi
import androidx.media3.ui.PlayerView
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.clock
import io.github.intity01.wavi.core.fileName

@Composable
fun FilePage(item: Item, desk: Desk) {
    val words = LocalWords.current
    val playing = rememberPlaying(item.file, item.seconds)
    Column(Modifier.fillMaxSize()) {
        TopBar("", desk::back) { IconAct(Icons.dots, words.menuOf(item.title)) { desk.panel = Panel.Menu(item.id) } }
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 20.dp)) {
            if (item.kind == Kind.VIDEO) Film(playing) else Cover(item.picture, null, 210.dp, 16.dp)
            Text(item.title, Modifier.padding(top = 16.dp), fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            if (item.by.isNotEmpty()) Text(item.by, color = colors.onSurfaceVariant)
            Text(joined(item.site, item.format), color = colors.onSurfaceVariant, fontSize = 14.sp)
            if (playing.broken) Text(words.fileGone, Modifier.padding(vertical = 16.dp), color = colors.error) else Controls(playing)
            Actions(item, desk)
        }
    }
}

@Composable
private fun Controls(playing: Playing) = Row(Modifier.padding(vertical = 12.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
    val words = LocalWords.current
    FilledIconButton(playing::toggle, Modifier.size(56.dp), shape = RoundedCornerShape(16.dp)) {
        Icon(if (playing.on) Icons.pause else Icons.play, if (playing.on) words.pause else words.play)
    }
    Column(Modifier.weight(1f)) {
        val now = clock((playing.position / 1000).toInt())
        val end = clock((playing.length / 1000).toInt())
        Slider(
            value = playing.position.toFloat().coerceAtMost(playing.length.toFloat()), onValueChange = { playing.seek(it.toLong()) },
            valueRange = 0f..playing.length.toFloat().coerceAtLeast(1f),
            modifier = Modifier.semantics { contentDescription = words.position; stateDescription = "$now / $end" },
            colors = SliderDefaults.colors(inactiveTrackColor = colors.outlineVariant, activeTickColor = Color.Transparent, inactiveTickColor = Color.Transparent),
        )
        Row {
            Text(now, Modifier.weight(1f), color = colors.onSurfaceVariant, fontSize = 14.sp)
            Text(end, color = colors.onSurfaceVariant, fontSize = 14.sp)
        }
    }
}

@Composable
private fun Actions(item: Item, desk: Desk) {
    val words = LocalWords.current
    val context = LocalContext.current
    val mime = remember(item.file) { runCatching { desk.app.library.mime(item.file) }.getOrDefault("*/*") }
    val place = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(mime)) { to -> to?.let { desk.saveCopy(item, it) } }
    if (item.kind == Kind.SOUND) Act(Icons.tune, words.tool, more = true) { desk.go(Page.Tool(item.id)) }
    Act(Icons.share, words.share) { if (!share(context, item, desk.app.library)) desk.tell(words.fileGone) }
    Act(Icons.save, words.saveCopy) { runCatching { place.launch(fileName(item.title)) }.onFailure { desk.tell(words.notSaved) } }
    Act(Icons.edit, words.edit) { desk.panel = Panel.Edit(item.id) }
}

@androidx.annotation.OptIn(UnstableApi::class)
@Composable
private fun Film(playing: Playing) = AndroidView(
    factory = { PlayerView(it).apply { useController = false; keepScreenOn = true } },
    update = { it.player = playing.player },
    modifier = Modifier.fillMaxWidth().heightIn(max = 420.dp).aspectRatio(16f / 10f).clip(RoundedCornerShape(16.dp)),
)
