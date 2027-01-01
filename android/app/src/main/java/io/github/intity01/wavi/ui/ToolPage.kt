package io.github.intity01.wavi.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.media3.common.PlaybackParameters
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.pitchOf
import io.github.intity01.wavi.core.toneText
import kotlinx.coroutines.delay

private const val TRY_MS = 25_000L

@Composable
fun ToolPage(item: Item, desk: Desk) {
    val words = LocalWords.current
    val playing = rememberPlaying(item.file, item.seconds)
    var tone by remember { mutableIntStateOf(0) }
    var speed by remember { mutableIntStateOf(100) }
    val changed = tone != 0 || speed != 100
    LaunchedEffect(tone, speed) { playing.player.playbackParameters = PlaybackParameters(speed / 100f, pitchOf(tone).toFloat()) }
    LaunchedEffect(playing.on) {
        if (!playing.on) return@LaunchedEffect
        delay(TRY_MS)
        playing.player.pause()
    }
    Column(Modifier.fillMaxSize()) {
        TopBar(words.tool, desk::back)
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp), Arrangement.spacedBy(12.dp)) {
            Row(Modifier.padding(bottom = 8.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
                Cover(item.picture, 68.dp, 52.dp)
                Text(item.title, Modifier.weight(1f), fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
            }
            Steps(words.key, if (tone == 0) words.original else toneText(tone), Icons.minus, words.lower, Icons.plus, words.higher, tone > -6, tone < 6) { tone += it }
            Steps(words.speed, "$speed%", Icons.minus, words.slower, Icons.plus, words.faster, speed > 50, speed < 150) { speed += it * 5 }
            if (playing.broken) Text(words.fileGone, color = colors.error) else QuietButton(if (playing.on) words.stopListen else words.listen, Modifier.fillMaxWidth()) { listen(playing) }
            if (changed) WordButton(words.putBack, Modifier.align(Alignment.CenterHorizontally)) {
                tone = 0
                speed = 100
            }
        }
        HorizontalDivider(color = colors.outlineVariant)
        Column(Modifier.padding(horizontal = 20.dp, vertical = 12.dp), Arrangement.spacedBy(8.dp)) {
            Text(words.makeNote, Modifier.fillMaxWidth(), color = colors.onSurfaceVariant, fontSize = 14.sp, textAlign = TextAlign.Center)
            MainButton(words.make, Modifier.fillMaxWidth(), enabled = changed && !playing.broken) { desk.make(item, tone, speed) }
        }
    }
}

/** Starts a third of the way in, where songs are usually past the opening. */
private fun listen(playing: Playing) {
    if (playing.player.isPlaying) return playing.player.pause()
    playing.seek(if (playing.length > 3 * TRY_MS) playing.length / 3 else 0)
    playing.player.play()
}

@Composable
private fun Steps(
    name: String, value: String, less: ImageVector, lessName: String, more: ImageVector, moreName: String,
    canLess: Boolean, canMore: Boolean, onStep: (Int) -> Unit,
) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Text(name, fontWeight = FontWeight.SemiBold)
    Row(verticalAlignment = Alignment.CenterVertically) {
        StepButton(less, lessName, canLess) { onStep(-1) }
        Text(
            value, Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite },
            fontSize = 24.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center,
        )
        StepButton(more, moreName, canMore) { onStep(1) }
    }
}

@Composable
private fun StepButton(icon: ImageVector, name: String, enabled: Boolean, onClick: () -> Unit) = OutlinedIconButton(
    onClick, Modifier.size(56.dp), enabled = enabled, shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, if (enabled) colors.outline else colors.outlineVariant),
) { Icon(icon, name) }
