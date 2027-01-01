package io.github.intity01.wavi.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import io.github.intity01.wavi.data.Choices
import io.github.intity01.wavi.data.Look

// The same colours as docs/DESIGN.md.
private val Light = lightColorScheme(
    primary = Color(0xFFB3245A), onPrimary = Color.White, secondaryContainer = Color(0xFFFBE4EB), onSecondaryContainer = Color(0xFFB3245A),
    background = Color(0xFFFFFBFA), onBackground = Color(0xFF231A1E), surface = Color(0xFFFFFBFA), onSurface = Color(0xFF231A1E),
    onSurfaceVariant = Color(0xFF6B5560), outline = Color(0xFF8C7480), outlineVariant = Color(0xFFE2D6D5), error = Color(0xFFB42318),
    surfaceContainerLow = Color(0xFFFFFBFA), surfaceContainer = Color(0xFFFFFFFF), surfaceContainerHigh = Color(0xFFFFFFFF),
    surfaceContainerHighest = Color(0xFFF6EEEC), inverseSurface = Color(0xFF231A1E), inverseOnSurface = Color(0xFFFFFBFA), inversePrimary = Color(0xFFF59BBB),
)
private val Dark = darkColorScheme(
    primary = Color(0xFFF59BBB), onPrimary = Color(0xFF171315), secondaryContainer = Color(0xFF33242B), onSecondaryContainer = Color(0xFFF59BBB),
    background = Color(0xFF171315), onBackground = Color(0xFFF7EFF2), surface = Color(0xFF171315), onSurface = Color(0xFFF7EFF2),
    onSurfaceVariant = Color(0xFFC3AFB8), outline = Color(0xFF8B7480), outlineVariant = Color(0xFF4A3B42), error = Color(0xFFFF9C8F),
    surfaceContainerLow = Color(0xFF211B1E), surfaceContainer = Color(0xFF211B1E), surfaceContainerHigh = Color(0xFF211B1E),
    surfaceContainerHighest = Color(0xFF33242B), inverseSurface = Color(0xFFF7EFF2), inverseOnSurface = Color(0xFF171315), inversePrimary = Color(0xFFB3245A),
)

val LocalWords = staticCompositionLocalOf { wordsFor(false) }

/** The berry of the ribbon in Wavi's own art. */
val ribbonColor: Color @Composable get() = if (colors.background.luminance() > 0.5f) Color(0xFFE0527F) else Color(0xFFF59BBB)

val colors: ColorScheme @Composable get() = MaterialTheme.colorScheme

@Composable
fun isDark(choices: Choices) = when (choices.look) {
    Look.SYSTEM -> isSystemInDarkTheme()
    Look.LIGHT -> false
    Look.DARK -> true
}

@Composable
fun WaviTheme(choices: Choices, content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isDark(choices)) Dark else Light) {
        CompositionLocalProvider(LocalWords provides wordsFor(choices.thai), content = content)
    }
}
