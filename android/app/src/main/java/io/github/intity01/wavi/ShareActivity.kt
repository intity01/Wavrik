package io.github.intity01.wavi

import android.content.Intent
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import io.github.intity01.wavi.core.findLink
import io.github.intity01.wavi.ui.AddFlow
import io.github.intity01.wavi.ui.AddSheet
import io.github.intity01.wavi.ui.Adding
import io.github.intity01.wavi.ui.WaviTheme
import io.github.intity01.wavi.ui.rememberAskNotify
import io.github.intity01.wavi.ui.wordsFor

/** Opens over the app the link came from, and leaves people there when the download has started. */
class ShareActivity : ComponentActivity() {
    private val flow: AddFlow by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val settings = (application as WaviApp).settings
        val words = wordsFor(settings.choices.value.thai)
        if (flow.state is Adding.Hidden) {
            val link = intent.getStringExtra(Intent.EXTRA_TEXT)?.let(::findLink)
            if (link == null) {
                Toast.makeText(this, words.noLinkShared, Toast.LENGTH_LONG).show()
                return finish()
            }
            flow.read(link)
        }
        setContent {
            val choices by settings.choices.collectAsState()
            var started by remember { mutableStateOf(false) }
            val askNotify = rememberAskNotify(settings) { finish() }
            LaunchedEffect(flow.state) { if (flow.state is Adding.Hidden && !started) finish() }
            WaviTheme(choices) {
                AddSheet(flow, ::signIn) {
                    started = true
                    Toast.makeText(this, words.started(flow.download()), Toast.LENGTH_SHORT).show()
                    askNotify()
                }
            }
        }
    }

    private fun signIn(link: String) {
        startActivity(Intent(this, MainActivity::class.java).putExtra(MainActivity.SIGN_IN_LINK, link).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        finish()
    }
}
