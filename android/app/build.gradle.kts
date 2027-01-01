import java.net.URI
import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

// The engine library ships a yt-dlp from 2025. Sites change often, so the app carries a newer, checked one.
val engineVersion = "2026.12.12"
val engineSha256 = "64dc23fcd1838b1c085d20b4e60c63add7d8847f93348f58f28dc91ddf9a07cf"

abstract class FetchEngine : DefaultTask() {
    @get:Input abstract val version: Property<String>
    @get:Input abstract val sha256: Property<String>
    @get:OutputDirectory abstract val output: DirectoryProperty

    @TaskAction
    fun fetch() {
        val link = "https://github.com/yt-dlp/yt-dlp/releases/download/${version.get()}/yt-dlp"
        val bytes = URI(link).toURL().openStream().use { it.readBytes() }
        val found = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
        check(found == sha256.get()) { "yt-dlp ${version.get()} does not match its checksum: $found" }
        output.get().dir("raw").asFile.apply { mkdirs() }.resolve("ytdlp").writeBytes(bytes)
    }
}

val fetchEngine = tasks.register<FetchEngine>("fetchEngine") {
    version.set(engineVersion)
    sha256.set(engineSha256)
}

android {
    namespace = "io.github.intity01.wavi"
    compileSdk { version = release(37) { minorApiLevel = 2 } }
    defaultConfig {
        applicationId = "io.github.intity01.wavi"
        minSdk = 29
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
        ndk { abiFilters += "arm64-v8a" }
        buildConfigField("String", "ENGINE", "\"$engineVersion\"")
    }
    // The trial build is signed with this computer's own test key. A public release needs its own key first.
    buildTypes { release { signingConfig = signingConfigs.getByName("debug") } }
    testOptions { unitTests.isIncludeAndroidResources = true }
    buildFeatures { compose = true; buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    // Python and FFmpeg are started as programs, so they must be unpacked when the app is installed.
    packaging {
        jniLibs { useLegacyPackaging = true; keepDebugSymbols += "**/*.zip.so" }
        resources { excludes += "META-INF/{AL2.0,LGPL2.1,LICENSE*,NOTICE*,DEPENDENCIES}" }
    }
}

androidComponents {
    onVariants { it.sources.res?.addGeneratedSourceDirectory(fetchEngine, FetchEngine::output) }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.12.00"))
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.activity:activity-compose:1.13.1")
    implementation("androidx.media3:media3-exoplayer:1.11.2")
    implementation("androidx.media3:media3-ui:1.11.2")
    implementation("io.github.junkfood02.youtubedl-android:library:0.18.1")
    implementation("io.github.junkfood02.youtubedl-android:ffmpeg:0.18.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("androidx.compose.ui:ui-test-junit4")
    testImplementation("org.robolectric:robolectric:4.18.1")
    testImplementation("io.github.takahirom.roborazzi:roborazzi:1.85.0")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    testImplementation("org.json:json:20240303")
}
