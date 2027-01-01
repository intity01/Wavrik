package io.github.intity01.wavi.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.intity01.wavi.core.Clip
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.clock
import io.github.intity01.wavi.core.siteOf

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Sheet(onClose: () -> Unit, content: @Composable ColumnScope.() -> Unit) = ModalBottomSheet(
    onDismissRequest = onClose,
    sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
    containerColor = colors.surfaceContainerLow,
    contentColor = colors.onSurface,
    tonalElevation = 0.dp,
) { Column(Modifier.fillMaxWidth().padding(horizontal = 20.dp).padding(bottom = 20.dp), content = content) }

@Composable
fun AddSheet(flow: AddFlow, onSignIn: (String) -> Unit, onDownload: () -> Unit) {
    val state = flow.state
    if (state is Adding.Hidden) return
    Sheet(onClose = flow::close) {
        when (state) {
            is Adding.Reading -> Said(Pose.LOADING, LocalWords.current.reading, LocalWords.current.firstTime)
            is Adding.Failed -> Failed(state, { flow.read(state.link) }, { onSignIn(state.link) })
            is Adding.Ready -> Ready(state, flow, onDownload)
            Adding.Hidden -> Unit
        }
    }
}

@Composable
private fun Said(pose: Pose, title: String, note: String = "") = Column(
    Modifier.fillMaxWidth().padding(vertical = 24.dp).semantics(mergeDescendants = true) { liveRegion = LiveRegionMode.Polite },
    Arrangement.spacedBy(8.dp), Alignment.CenterHorizontally,
) {
    Wavi(pose, Modifier.size(112.dp))
    Text(title, Modifier.padding(top = 8.dp), fontSize = 18.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center)
    if (note.isNotEmpty()) Text(note, color = colors.onSurfaceVariant, textAlign = TextAlign.Center)
}

@Composable
private fun Failed(state: Adding.Failed, onAgain: () -> Unit, onSignIn: () -> Unit) {
    val words = LocalWords.current
    Said(Pose.FAILED, words.why(state.why, siteOf(state.link)))
    val sign = canSignIn(state.link, state.why)
    MainButton(if (sign) words.signIn else words.retry, Modifier.fillMaxWidth(), onClick = if (sign) onSignIn else onAgain)
}

@Composable
private fun ColumnScope.Ready(state: Adding.Ready, flow: AddFlow, onDownload: () -> Unit) {
    val words = LocalWords.current
    val many = state.clip.songs.isNotEmpty()
    LazyColumn(Modifier.weight(1f, fill = false)) {
        item { Head(state.clip) }
        item { if (state.clip.soundOnly) Text(words.onlySound, Modifier.padding(vertical = 8.dp), color = colors.onSurfaceVariant) else Kinds(state.kind, flow) }
        item { Formats(state, flow) }
        itemsIndexed(state.clip.songs) { n, song ->
            val on = n in state.picked
            Row(
                Modifier.fillMaxWidth().heightIn(min = 52.dp).toggleable(on, role = Role.Checkbox) { flow.flip(n) },
                Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
            ) {
                Checkbox(on, null)
                Text(song.title, Modifier.weight(1f), maxLines = 2, overflow = TextOverflow.Ellipsis)
                if (song.seconds > 0) Text(clock(song.seconds), color = colors.onSurfaceVariant)
            }
        }
    }
    Text(if (state.kind == Kind.SOUND) words.placeSound else words.placeVideo, Modifier.padding(vertical = 12.dp), color = colors.onSurfaceVariant, fontSize = 14.sp)
    val text = if (many) words.downloadMany(state.picked.size) else words.download
    MainButton(text, Modifier.fillMaxWidth(), enabled = !many || state.picked.isNotEmpty(), onClick = onDownload)
}

@Composable
private fun Head(clip: Clip) = Row(Modifier.padding(bottom = 14.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
    Cover(clip.picture, 104.dp, 76.dp)
    Column(Modifier.weight(1f), Arrangement.spacedBy(4.dp)) {
        Text(clip.title, fontSize = 17.sp, fontWeight = FontWeight.SemiBold, maxLines = 3, overflow = TextOverflow.Ellipsis)
        val length = if (clip.seconds > 0) clock(clip.seconds) else ""
        Text(joined(clip.site, clip.by, length), color = colors.onSurfaceVariant, fontSize = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun Kinds(now: Kind, flow: AddFlow) = Row(Modifier.fillMaxWidth().selectableGroup(), Arrangement.spacedBy(8.dp)) {
    Pick(LocalWords.current.sound, now == Kind.SOUND, Modifier.weight(1f)) { flow.pick(Kind.SOUND) }
    Pick(LocalWords.current.video, now == Kind.VIDEO, Modifier.weight(1f)) { flow.pick(Kind.VIDEO) }
}

@Composable
private fun Formats(state: Adding.Ready, flow: AddFlow) = Column(Modifier.padding(top = 8.dp).selectableGroup()) {
    val formats = formatsOf(state.kind, state.clip)
    for (format in formats) {
        val on = state.format == format
        Row(
            Modifier.fillMaxWidth().heightIn(min = 48.dp).selectable(on, role = Role.RadioButton) { flow.pick(format) },
            Arrangement.spacedBy(12.dp), Alignment.CenterVertically,
        ) {
            RadioButton(on, null)
            Text(format, Modifier.width(64.dp), fontWeight = FontWeight.SemiBold)
            Text(LocalWords.current.formatNote(format, sharpest = format == formats.first()), color = colors.onSurfaceVariant)
        }
    }
}

fun joined(vararg parts: String) = parts.filter { it.isNotEmpty() }.joinToString(" · ")
