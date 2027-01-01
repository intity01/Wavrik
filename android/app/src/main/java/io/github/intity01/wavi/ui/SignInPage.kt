package io.github.intity01.wavi.ui

import android.annotation.SuppressLint
import android.content.Context
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import io.github.intity01.wavi.core.hostOf

/** The site's own page. Wavi runs none of its own code in it, and always shows whose page it is. */
@Composable
fun SignInPage(page: Page.SignIn, onClose: () -> Unit, onDone: () -> Unit) {
    val words = LocalWords.current
    var host by remember { mutableStateOf(hostOf(page.site.page)) }
    var web by remember { mutableStateOf<WebView?>(null) }
    BackHandler { if (web?.canGoBack() == true) web?.goBack() else onClose() }
    Column(Modifier.fillMaxSize()) {
        TopBar(words.signInTo(page.site.name), onClose, Icons.close, words.close)
        Text(host, Modifier.padding(horizontal = 20.dp), fontSize = 14.sp)
        Text(words.signInBody, Modifier.padding(start = 20.dp, end = 20.dp, bottom = 10.dp), color = colors.onSurfaceVariant, fontSize = 14.sp)
        HorizontalDivider(color = colors.outlineVariant)
        AndroidView(
            factory = { context -> webView(context) { host = hostOf(it) }.also { web = it; it.loadUrl(page.site.page) } },
            modifier = Modifier.weight(1f).fillMaxWidth(),
            onRelease = { it.destroy() },
        )
        HorizontalDivider(color = colors.outlineVariant)
        MainButton(words.signInDone, Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 10.dp), onClick = onDone)
    }
}

@SuppressLint("SetJavaScriptEnabled") // Sign-in pages do not work without it.
private fun webView(context: Context, onHost: (String) -> Unit) = WebView(context).apply {
    settings.javaScriptEnabled = true
    settings.domStorageEnabled = true
    settings.allowFileAccess = false
    settings.allowContentAccess = false
    webViewClient = object : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) = request.url.scheme != "https"
        override fun doUpdateVisitedHistory(view: WebView, url: String, isReload: Boolean) = onHost(url)
    }
}
