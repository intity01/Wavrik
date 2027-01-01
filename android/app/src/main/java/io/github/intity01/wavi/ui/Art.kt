package io.github.intity01.wavi.ui

import android.content.Context
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.util.concurrent.ConcurrentHashMap
import android.provider.Settings as Phone

enum class Pose(val file: String, val frameMs: Long = 0) { IDLE("idle"), LOADING("loading", 100), PROCESSING("processing", 125), DONE("done"), FAILED("failed") }

private class Frame(val ink: Path, val ribbon: Path)

private val frames = ConcurrentHashMap<Pose, List<Frame>>()

private fun framesOf(context: Context, pose: Pose): List<Frame> = frames.getOrPut(pose) {
    val all = JSONObject(context.assets.open("wavi.json").use { it.readBytes().decodeToString() }).getJSONArray(pose.file)
    (0 until all.length()).map { Frame(path(all.getJSONArray(it).getString(0)), path(all.getJSONArray(it).getString(1))) }
}

private fun path(text: String) = PathParser().parsePathString(text).toPath().apply { fillType = PathFillType.EvenOdd }

/** Wavi. Always beside words that say the same thing, so screen readers skip it. Still when motion is turned off. */
@Composable
fun Wavi(pose: Pose, modifier: Modifier, ink: Color = colors.onSurface, ribbon: Color = ribbonColor) {
    val context = LocalContext.current
    val art by produceState(frames[pose].orEmpty(), pose) { value = withContext(Dispatchers.Default) { framesOf(context, pose) } }
    var now by remember(pose) { mutableIntStateOf(0) }
    if (pose.frameMs > 0) LaunchedEffect(pose) {
        val moves = Phone.Global.getFloat(context.contentResolver, Phone.Global.ANIMATOR_DURATION_SCALE, 1f) > 0f
        while (moves) {
            delay(pose.frameMs)
            now = (now + 1) % art.size.coerceAtLeast(1)
        }
    }
    Canvas(modifier) {
        scale(size.minDimension / 1000f, Offset.Zero) {
            val frame = art.getOrNull(now) ?: return@scale
            drawPath(frame.ink, ink)
            drawPath(frame.ribbon, ribbon)
        }
    }
}

object Icons {
    val settings = line("M3 7h3.5M11.5 7H21M6.5 7a2.5 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0M3 17h9.500M17.500 17H21M12.500 17a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0")
    val stop = line("M8.500 6.500h7a2 2 0 0 1 2 2v7a2 2 0 0 1 -2 2h-7a2 2 0 0 1 -2 -2v-7a2 2 0 0 1 2 -2z")
    val dots = solid("M3.200 12a1.800 1.800 0 1 0 3.600 0a1.800 1.800 0 1 0 -3.600 0M10.200 12a1.800 1.800 0 1 0 3.600 0a1.800 1.800 0 1 0 -3.600 0M17.200 12a1.800 1.800 0 1 0 3.600 0a1.800 1.800 0 1 0 -3.600 0")
    val play = solid("M8 5.200v13.600c0 .8 .9 1.300 1.600 .8l9.600 -6.800c.6 -.4 .6 -1.200 0 -1.600L9.600 4.400C8.900 3.900 8 4.400 8 5.200z")
    val pause = solid("M6.500 5h4v14h-4zM13.500 5h4v14h-4z")
    val tune = line("M9 18V6l10 -2v12M4 18a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0M14 16a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0")
    val share = line("M8.200 10.800l7.600 -4.100M8.200 13.200l7.600 4.100M15.500 5.500a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0M3.500 12a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0M15.500 18.500a2.500 2.500 0 1 0 5 0a2.500 2.500 0 1 0 -5 0")
    val save = line("M12 4v11M7.500 11l4.500 4.500l4.500 -4.500M5 20h14")
    val edit = line("M5 19l1 -4L16.500 4.500l3 3L9 18l-4 1z")
    val next = line("M9.500 6l6 6l-6 6")
    val minus = line("M6 12h12")
    val plus = line("M6 12h12M12 6v12")
    val close = line("M6 6l12 12M18 6L6 18")
    val back = line("M20 12H5M11 5.500L4.500 12l6.500 6.500")
    val again = line("M19 12a7 7 0 1 1 -2.200 -5.100M19 4v4h-4")
    val remove = line("M3.500 12a8.500 8.500 0 1 0 17 0a8.500 8.500 0 1 0 -17 0M8.500 12h7")
    val bin = line("M5 7h14M10 7V4.500h4V7M7 7l.8 12.500h8.400L17 7")

    private fun line(text: String) = icon { addPath(addPathNodes(text), stroke = SolidColor(Color.Black), strokeLineWidth = 2f, strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round) }

    private fun solid(text: String) = icon { addPath(addPathNodes(text), fill = SolidColor(Color.Black)) }

    private fun icon(draw: ImageVector.Builder.() -> Unit) = ImageVector.Builder(defaultWidth = 24.dp, defaultHeight = 24.dp, viewportWidth = 24f, viewportHeight = 24f).apply(draw).build()
}
