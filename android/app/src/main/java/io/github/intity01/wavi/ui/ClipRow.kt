package io.github.intity01.wavi.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.intity01.wavi.core.Item
import io.github.intity01.wavi.core.Stage
import io.github.intity01.wavi.core.clock

@Composable
fun ClipRow(item: Item, waitsForWifi: Boolean, desk: Desk) {
    val words = LocalWords.current
    val open = { if (item.stage == Stage.OK) desk.open(item.id) else desk.panel = Panel.Menu(item.id) }
    Row(
        Modifier.fillMaxWidth().clickable(onClick = open).padding(start = 20.dp, end = 8.dp, top = 8.dp, bottom = 8.dp),
        Arrangement.spacedBy(14.dp), Alignment.CenterVertically,
    ) {
        Front(item)
        Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp)) {
            Text(item.title, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            val failed = item.stage == Stage.FAIL
            Text(stateLine(item, waitsForWifi, words), color = if (failed) colors.error else colors.onSurfaceVariant, fontSize = 14.sp, maxLines = if (failed) 3 else 1, overflow = TextOverflow.Ellipsis)
            if (item.stage == Stage.LOAD || item.stage == Stage.WORK) LinearProgressIndicator(
                progress = { item.percent / 100f }, modifier = Modifier.fillMaxWidth().padding(top = 3.dp),
                color = colors.primary, trackColor = colors.outlineVariant, gapSize = 0.dp, drawStopIndicator = {},
            )
        }
        when (item.stage) {
            Stage.OK -> IconAct(Icons.dots, words.menuOf(item.title)) { desk.panel = Panel.Menu(item.id) }
            Stage.STOP -> WordButton(words.resume) { desk.again(item) }
            Stage.FAIL -> WordButton(if (canSignIn(item.link, item.why)) words.signIn else words.retry) { desk.again(item) }
            else -> IconAct(Icons.stop, words.stopOf(item.title)) { desk.app.downloads.stop(item.id) }
        }
    }
}

@Composable
private fun Front(item: Item) {
    val pose = when (item.stage) {
        Stage.FAIL -> Pose.FAILED
        Stage.WORK -> Pose.PROCESSING
        else -> return Cover(item.picture, 68.dp, 52.dp)
    }
    Box(Modifier.size(68.dp, 52.dp).clip(RoundedCornerShape(8.dp)).background(colors.secondaryContainer), Alignment.Center) { Wavi(pose, Modifier.size(44.dp)) }
}

fun stateLine(item: Item, waitsForWifi: Boolean, words: Words): String = when (item.stage) {
    Stage.QUEUE -> if (waitsForWifi) words.waitWifi else words.queue
    Stage.LOAD -> if (item.percent == 0f) words.starting else joined("${item.percent.toInt()}%", if (item.left > 0) words.left(item.left) else "")
    Stage.WORK -> words.making
    Stage.STOP -> words.stopped
    Stage.FAIL -> words.why(item.why, item.site)
    Stage.OK -> joined(item.site, item.format, if (item.seconds > 0) clock(item.seconds) else "")
}
