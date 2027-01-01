package io.github.intity01.wavi

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import io.github.intity01.wavi.ui.AddFlow
import io.github.intity01.wavi.ui.Desk
import io.github.intity01.wavi.ui.Root
import io.github.intity01.wavi.ui.WaviTheme
import io.github.intity01.wavi.ui.isDark

class MainActivity : ComponentActivity() {
    private val desk: Desk by viewModels()
    private val flow: AddFlow by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        if (savedInstanceState == null) signInFrom(intent)
        setContent {
            val choices by desk.app.settings.choices.collectAsState()
            val dark = isDark(choices)
            LaunchedEffect(dark) {
                val bars = if (dark) SystemBarStyle.dark(Color.TRANSPARENT) else SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
                enableEdgeToEdge(bars, bars)
            }
            WaviTheme(choices) { Root(desk, flow) }
        }
    }

    override fun onStart() {
        super.onStart()
        desk.app.downloads.pump() // Picks up what Android did not allow while Wavi was away.
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        signInFrom(intent)
    }

    /** The share screen sends people here when a link needs a sign-in. Only known sites have a page to open. */
    private fun signInFrom(intent: Intent) {
        intent.getStringExtra(SIGN_IN_LINK)?.let(desk::signIn)
    }

    companion object { const val SIGN_IN_LINK = "sign_in_link" }
}
