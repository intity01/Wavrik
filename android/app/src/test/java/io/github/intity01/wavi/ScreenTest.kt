package io.github.intity01.wavi

import androidx.activity.ComponentActivity
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.*
import androidx.lifecycle.ViewModelProvider
import com.github.takahirom.roborazzi.ExperimentalRoborazziApi
import com.github.takahirom.roborazzi.RoborazziOptions
import com.github.takahirom.roborazzi.RoborazziTaskType
import com.github.takahirom.roborazzi.captureScreenRoboImage
import io.github.intity01.wavi.engine.LoadFailed
import io.github.intity01.wavi.core.*
import io.github.intity01.wavi.data.Choices
import io.github.intity01.wavi.data.Look
import io.github.intity01.wavi.ui.AddFlow
import io.github.intity01.wavi.ui.Desk
import io.github.intity01.wavi.ui.Page
import io.github.intity01.wavi.ui.Panel
import io.github.intity01.wavi.ui.Root
import io.github.intity01.wavi.ui.WaviTheme
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue

/** Draws every screen and presses its buttons. The pictures go to build/screens. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w390dp-h844dp-xhdpi")
class ScreenTest {
    @get:Rule val screen = createAndroidComposeRule<ComponentActivity>()
    private lateinit var desk: Desk
    private lateinit var flow: AddFlow
    private val app get() = desk.app

    @Before
    fun open() {
        desk = ViewModelProvider(screen.activity)[Desk::class.java]
        flow = ViewModelProvider(screen.activity)[AddFlow::class.java]
        app.settings.change { Choices() }
        app.items.all.value.forEach { app.items.remove(it.id) }
        screen.setContent {
            val choices by app.settings.choices.collectAsState()
            WaviTheme(choices) { Root(desk, flow) }
        }
    }

    private fun fill() = app.items.add(
        listOf(
            row(6, "Rain on a tin roof (+1)", Stage.WORK).copy(percent = 30f),
            row(5, "เดินตลาดกลางคืน เชียงใหม่ กับเพื่อนสมัยเรียน", Stage.LOAD).copy(kind = Kind.VIDEO, percent = 38f, left = 70),
            row(4, "Throwing a tall pot", Stage.FAIL).copy(link = "https://www.instagram.com/p/x/", site = "Instagram", why = Why.SIGN_IN),
            row(3, "Rain on a tin roof", Stage.OK),
            row(2, "Last bus home", Stage.STOP),
            row(1, "Morning swell at the pier", Stage.QUEUE),
        ),
    )

    private fun row(id: Long, title: String, stage: Stage) =
        Item(id, "https://youtu.be/$id", title, "Slow Room", "YouTube", seconds = 212, stage = stage, file = if (stage == Stage.OK) "content://media/$id" else "")

    @OptIn(ExperimentalRoborazziApi::class)
    private fun shot(name: String) {
        screen.waitForIdle()
        captureScreenRoboImage("build/screens/$name.png", RoborazziOptions(taskType = RoborazziTaskType.Record))
    }

    private fun both(name: String) {
        shot("$name-en")
        app.settings.change { it.copy(thai = true, look = Look.DARK) }
        shot("$name-th-dark")
    }

    private val clip = Clip("https://youtu.be/a", "Paper lanterns", "Slow Room", "YouTube", 198, "", soundOnly = false)

    @Test fun fallsBackToTheUsualWayOfAsking() {
        val engine = (screen.activity.application as WaviApp).engine
        fun tries(link: String, why: Why?): List<Boolean> = mutableListOf<Boolean>().also { asked ->
            runCatching { engine.quickFirst(link) { quick -> asked += quick; if (quick && why != null) throw LoadFailed(why) } }
        }
        assertEquals(listOf(true), tries("https://youtu.be/a", null))
        assertEquals(listOf(true, false), tries("https://youtu.be/a", Why.SIGN_IN))
        assertEquals(listOf(true), tries("https://youtu.be/a", Why.GONE))
        assertEquals(listOf(false), tries("https://vimeo.com/1", null))
    }

    @Test fun launcherIcon() {
        val picture = android.graphics.Bitmap.createBitmap(432, 432, android.graphics.Bitmap.Config.ARGB_8888)
        screen.activity.getDrawable(R.mipmap.ic_wavi)!!.apply { setBounds(0, 0, 432, 432) }.draw(android.graphics.Canvas(picture))
        java.io.File("build/screens").mkdirs()
        java.io.File("build/screens/icon.png").outputStream().use { picture.compress(android.graphics.Bitmap.CompressFormat.PNG, 100, it) }
        assertEquals(0xFFD9497F.toInt(), picture.getPixel(216, 40))
    }

    @Test fun empty() = both("empty")

    @Test fun list() {
        fill()
        both("list")
    }

    @Test fun addOne() {
        flow.show(clip)
        both("add")
        screen.onNodeWithText("720p").assertDoesNotExist()
        screen.onAllNodesWithText("วิดีโอ").onLast().performClick()
        screen.onNodeWithText("720p").performClick()
        shot("add-video")
    }

    @Test fun addMany() {
        flow.show(clip.copy(title = "Night Shift Trio, live at the depot", soundOnly = true, songs = (1..12).map { Song("https://x.test/$it", "Song number $it", "Trio", 180 + it, "", 0) }))
        both("many")
        screen.onNodeWithText("Song number 1").performClick()
        screen.onNodeWithText("โหลด 11 ไฟล์").assertExists()
    }

    @Test fun failed() {
        flow.showFailure("https://www.instagram.com/p/x/", Why.SIGN_IN)
        both("failed")
    }

    @Test fun file() {
        fill()
        desk.open(3)
        both("file")
        desk.go(Page.Tool(3))
        screen.onNodeWithContentDescription("เพิ่มคีย์").performClick()
        both("tool")
        screen.onNodeWithText("ทำไฟล์ใหม่").performClick()
        assertEquals("Rain on a tin roof (+1)", app.items.all.value.first().title)
    }

    @Test fun menus() {
        fill()
        desk.panel = Panel.Menu(3)
        both("menu")
        desk.panel = Panel.Edit(3)
        both("edit")
        desk.panel = Panel.Sites
        both("sites")
        desk.panel = null
        desk.askDelete(app.items.find(3)!!)
        both("delete")
    }

    @Test fun settings() {
        app.settings.change { it.copy(signedIn = setOf("Instagram")) }
        desk.go(Page.Settings)
        both("settings")
    }

    @Test fun removingCanBeTakenBack() {
        fill()
        desk.remove(app.items.find(3)!!)
        both("removed")
        assertEquals(5, app.items.all.value.size)
        screen.onNodeWithText("Undo").performClick()
        assertEquals(listOf(6L, 5, 4, 3, 2, 1), app.items.all.value.map { it.id })
    }

    @Test @Config(sdk = [35], qualifiers = "w320dp-h568dp-xhdpi", fontScale = 1.6f) fun smallPhoneLargeText() {
        fill()
        both("small-list")
        desk.go(Page.Tool(3))
        shot("small-tool")
        desk.home()
        flow.show(clip)
        shot("small-add")
        flow.close()
        desk.go(Page.Settings)
        shot("small-settings")
    }
}
