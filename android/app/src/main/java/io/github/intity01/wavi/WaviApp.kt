package io.github.intity01.wavi

import android.app.Application
import io.github.intity01.wavi.data.Items
import io.github.intity01.wavi.data.Library
import io.github.intity01.wavi.data.Pictures
import io.github.intity01.wavi.data.Settings
import io.github.intity01.wavi.engine.Downloads
import io.github.intity01.wavi.engine.Engine
import io.github.intity01.wavi.engine.Maker
import io.github.intity01.wavi.engine.SignIns

/** Holds the parts that outlive a screen. */
class WaviApp : Application() {
    val settings by lazy { Settings(this) }
    val items by lazy { Items(filesDir) }
    val library by lazy { Library(contentResolver) }
    val pictures by lazy { Pictures(filesDir) }
    val signIns by lazy { SignIns(this, settings) }
    val engine by lazy { Engine(this, signIns) }
    val maker by lazy { Maker(this, engine, library) }
    val downloads by lazy { Downloads(this) }
}
