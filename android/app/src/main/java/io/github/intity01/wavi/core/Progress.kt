package io.github.intity01.wavi.core

private val PERCENT = Regex("""\[download]\s+(\d+(?:\.\d+)?)%""")
private val LEFT = Regex("""ETA\s+(?:(\d+):)?(\d+):(\d+)""")

/**
 * Turns the engine's lines into one bar that never goes back. A video comes as picture and then sound, each
 * counting to 100 by itself, so the picture fills the first nine tenths.
 */
class Progress(private val twoParts: Boolean) {
    private var part = 0
    var percent = 0f
        private set
    var left = 0
        private set

    /** True when the line changed something. */
    fun read(line: String): Boolean {
        if (line.startsWith("[download] Destination:")) {
            part++
            return false
        }
        val done = PERCENT.find(line)?.groupValues?.get(1)?.toFloatOrNull() ?: return false
        val whole = if (!twoParts) done else if (part <= 1) done * 0.9f else 90f + done * 0.1f
        percent = maxOf(percent, whole.coerceIn(0f, 99f))
        LEFT.find(line)?.destructured?.let { (h, m, s) -> left = (h.toIntOrNull() ?: 0) * 3600 + m.toInt() * 60 + s.toInt() }
        return true
    }
}
