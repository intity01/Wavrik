package io.github.intity01.wavi.ui

import android.graphics.Bitmap
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.intity01.wavi.WaviApp

/** The one filled button of a screen. */
@Composable
fun MainButton(text: String, modifier: Modifier = Modifier, enabled: Boolean = true, onClick: () -> Unit) =
    Button(onClick, modifier.heightIn(min = 52.dp), enabled = enabled, contentPadding = PaddingValues(horizontal = 22.dp, vertical = 8.dp)) {
        Text(text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center)
    }

@Composable
fun QuietButton(text: String, modifier: Modifier = Modifier, onClick: () -> Unit) =
    OutlinedButton(onClick, modifier.heightIn(min = 52.dp), border = BorderStroke(1.dp, colors.outline), colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.onSurface)) {
        Text(text, fontSize = 16.sp, textAlign = TextAlign.Center)
    }

@Composable
fun WordButton(text: String, modifier: Modifier = Modifier, onClick: () -> Unit) =
    TextButton(onClick, modifier.heightIn(min = 48.dp)) { Text(text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold) }

/** One choice out of a few, side by side. */
@Composable
fun Pick(text: String, on: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val shape = RoundedCornerShape(22.dp)
    Surface(
        modifier = modifier.heightIn(min = 44.dp).clip(shape).selectable(on, role = Role.RadioButton, onClick = onClick),
        shape = shape,
        color = if (on) colors.secondaryContainer else Color.Transparent,
        contentColor = if (on) colors.onSecondaryContainer else colors.onSurface,
        border = BorderStroke(1.dp, if (on) colors.primary else colors.outline),
    ) {
        Box(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), Alignment.Center) { Text(text, fontWeight = if (on) FontWeight.SemiBold else FontWeight.Normal) }
    }
}

/** A full-width action in a menu or under a file. */
@Composable
fun Act(icon: ImageVector?, text: String, note: String = "", color: Color = colors.onSurface, more: Boolean = false, onClick: () -> Unit) = Column {
    Row(Modifier.fillMaxWidth().heightIn(min = 54.dp).clickable(role = Role.Button, onClick = onClick), Arrangement.spacedBy(16.dp), Alignment.CenterVertically) {
        if (icon != null) Icon(icon, null, tint = color)
        Text(text, Modifier.weight(1f), color = color)
        if (note.isNotEmpty()) Text(note, color = colors.onSurfaceVariant)
        if (more) Icon(Icons.next, null, Modifier.size(20.dp))
    }
    HorizontalDivider(color = colors.outlineVariant)
}

@Composable
fun IconAct(icon: ImageVector, name: String, onClick: () -> Unit) = IconButton(onClick, Modifier.size(48.dp)) { Icon(icon, name) }

@Composable
fun TopBar(title: String, onBack: () -> Unit, backIcon: ImageVector = Icons.back, backName: String = LocalWords.current.back, end: @Composable () -> Unit = {}) =
    Row(Modifier.fillMaxWidth().padding(start = 4.dp, end = 8.dp, top = 4.dp, bottom = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        IconAct(backIcon, backName, onBack)
        Text(title, Modifier.weight(1f).padding(start = 8.dp), fontSize = 22.sp, maxLines = 1)
        end()
    }

@Composable
fun Cover(link: String, width: Dp?, height: Dp, round: Dp = 8.dp) {
    val pictures = (LocalContext.current.applicationContext as WaviApp).pictures
    val picture by produceState<Bitmap?>(pictures.inMemory(link), link) { value = pictures.get(link) }
    val size = (if (width == null) Modifier.fillMaxWidth() else Modifier.width(width)).height(height).clip(RoundedCornerShape(round)).background(colors.secondaryContainer)
    Box(size, Alignment.Center) {
        val shown = picture
        if (shown != null) Image(shown.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
        else Icon(Icons.tune, null, tint = colors.onSecondaryContainer)
    }
}

@Composable
fun Ask(title: String, body: String, yes: String, onNo: () -> Unit, onYes: () -> Unit) = AlertDialog(
    onDismissRequest = onNo,
    title = { Text(title, fontSize = 22.sp) },
    text = { Text(body, fontSize = 16.sp) },
    dismissButton = { WordButton(LocalWords.current.cancel, onClick = onNo) },
    confirmButton = { TextButton(onYes, Modifier.heightIn(min = 48.dp)) { Text(yes, color = colors.error, fontSize = 16.sp, fontWeight = FontWeight.SemiBold) } },
    containerColor = colors.surfaceContainerHigh,
)
