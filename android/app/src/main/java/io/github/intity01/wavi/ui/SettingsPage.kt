package io.github.intity01.wavi.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import io.github.intity01.wavi.BuildConfig
import io.github.intity01.wavi.core.Kind
import io.github.intity01.wavi.core.SIGN_IN_SITES
import io.github.intity01.wavi.data.Look

@Composable
fun SettingsPage(desk: Desk) {
    val words = LocalWords.current
    val settings = desk.app.settings
    val now by settings.choices.collectAsState()
    Column(Modifier.fillMaxSize()) {
        TopBar(words.settings, desk::back)
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 20.dp)) {
            Choose(words.saveAs, listOf(Kind.SOUND to words.sound, Kind.VIDEO to words.video), now.saveAs) { pick -> settings.change { it.copy(saveAs = pick) } }
            Choose(words.look, listOf(Look.SYSTEM to words.lookSystem, Look.LIGHT to words.light, Look.DARK to words.dark), now.look) { pick -> settings.change { it.copy(look = pick) } }
            Choose(words.language, listOf(true to "ไทย", false to "English"), now.thai) { pick -> settings.change { it.copy(thai = pick) } }
            HorizontalDivider(Modifier.padding(top = 12.dp), color = colors.outlineVariant)
            Row(
                Modifier.fillMaxWidth().heightIn(min = 56.dp).toggleable(now.wifiOnly, role = Role.Switch) { on ->
                    settings.change { it.copy(wifiOnly = on) }
                    desk.app.downloads.pump()
                },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(words.wifi, Modifier.weight(1f))
                Switch(now.wifiOnly, null)
            }
            HorizontalDivider(color = colors.outlineVariant)
            Accounts(now.signedIn, desk)
            HorizontalDivider(color = colors.outlineVariant)
            Act(null, words.sitesTitle, more = true) { desk.panel = Panel.Sites }
            Row(Modifier.padding(vertical = 16.dp)) {
                Text(words.version, Modifier.weight(1f))
                Text(BuildConfig.VERSION_NAME, color = colors.onSurfaceVariant)
            }
        }
    }
}

@Composable
private fun Accounts(signedIn: Set<String>, desk: Desk) = Column(Modifier.padding(vertical = 12.dp)) {
    val words = LocalWords.current
    Text(words.accounts, fontWeight = FontWeight.SemiBold)
    val sites = SIGN_IN_SITES.filter { it.name in signedIn }
    if (sites.isEmpty()) Text(words.noAccounts, Modifier.padding(top = 4.dp), color = colors.onSurfaceVariant)
    for (site in sites) Row(verticalAlignment = Alignment.CenterVertically) {
        Text(site.name, Modifier.weight(1f))
        WordButton(words.signOut) { desk.askSignOut(site) }
    }
}

/** The name above and the choices below, so long words and large text both fit. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun <T> Choose(name: String, all: List<Pair<T, String>>, now: T, onPick: (T) -> Unit) = Column(Modifier.padding(top = 12.dp)) {
    Text(name, Modifier.padding(bottom = 8.dp), fontWeight = FontWeight.SemiBold)
    FlowRow(Modifier.selectableGroup(), Arrangement.spacedBy(8.dp), Arrangement.spacedBy(8.dp)) {
        for ((value, word) in all) Pick(word, value == now) { onPick(value) }
    }
}
