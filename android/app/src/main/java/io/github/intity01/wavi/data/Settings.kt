package io.github.intity01.wavi.data

import android.content.Context
import androidx.core.content.edit
import io.github.intity01.wavi.core.Kind
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.Locale

enum class Look { SYSTEM, LIGHT, DARK }

data class Choices(
    val saveAs: Kind = Kind.SOUND,
    val wifiOnly: Boolean = true,
    val look: Look = Look.SYSTEM,
    val thai: Boolean = false,
    val signedIn: Set<String> = emptySet(),
)

class Settings(context: Context) {
    private val store = context.getSharedPreferences("choices", Context.MODE_PRIVATE)
    private val now = MutableStateFlow(read())
    val choices: StateFlow<Choices> = now

    /** Android's question about notifications comes once, at the first download. */
    var askedToNotify: Boolean
        get() = store.getBoolean("askedToNotify", false)
        set(value) = store.edit { putBoolean("askedToNotify", value) }

    fun change(edit: (Choices) -> Choices) {
        now.value = edit(now.value)
        val next = now.value
        store.edit {
            putString("saveAs", next.saveAs.name)
            putBoolean("wifiOnly", next.wifiOnly)
            putString("look", next.look.name)
            putBoolean("thai", next.thai)
            putStringSet("signedIn", next.signedIn)
        }
    }

    private fun read() = Choices(
        saveAs = Kind.entries.firstOrNull { it.name == store.getString("saveAs", "") } ?: Kind.SOUND,
        wifiOnly = store.getBoolean("wifiOnly", true),
        look = Look.entries.firstOrNull { it.name == store.getString("look", "") } ?: Look.SYSTEM,
        thai = store.getBoolean("thai", Locale.getDefault().language == "th"),
        signedIn = store.getStringSet("signedIn", emptySet()).orEmpty().toSet(),
    )
}
