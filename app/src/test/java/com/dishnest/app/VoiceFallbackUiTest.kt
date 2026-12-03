package com.dishnest.app

import android.Manifest
import android.speech.SpeechRecognizer
import androidx.activity.compose.setContent
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.lifecycle.ViewModelProvider
import com.dishnest.app.domain.Recipe
import com.dishnest.app.ui.CookingScreen
import com.dishnest.app.ui.DishNestTheme
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.annotation.LooperMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@LooperMode(LooperMode.Mode.PAUSED)
@Config(sdk = [28], qualifiers = "w1280dp-h800dp-land-mdpi", application = DishNestApp::class)
class VoiceFallbackUiTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()
    @Test fun unavailableRecognitionShowsTouchFallbackWithoutRequestingTheMicrophone() {
        Shadows.shadowOf(rule.activity.application).denyPermissions(Manifest.permission.RECORD_AUDIO)
        assertFalse(SpeechRecognizer.isRecognitionAvailable(rule.activity))
        val activity = Shadows.shadowOf(rule.activity)
        assertNull(activity.lastRequestedPermission)
        val recipe = Recipe(title = "Voice fallback fixture", steps = listOf("Use the touch controls.", "Continue with the next step."))
        rule.runOnUiThread {
            val vm = ViewModelProvider(rule.activity)[KitchenViewModel::class.java]
            rule.activity.setContent { DishNestTheme { CookingScreen(recipe, emptyList(), vm) {} } }
        }
        rule.onNodeWithText(rule.activity.getString(R.string.ui_tap_to_speak_8e8fa9)).performClick()
        rule.onNodeWithText(rule.activity.getString(R.string.voice_unavailable)).assertIsDisplayed()
        assertNull(activity.lastRequestedPermission)
        rule.onNodeWithText(rule.activity.getString(R.string.next)).assertExists()
    }

    @Test @Config(qualifiers = "w400dp-h800dp-port-night-mdpi")
    fun largeTextKeepsCookingControlsReachableWithoutARecognitionProvider() {
        Shadows.shadowOf(rule.activity.application).denyPermissions(Manifest.permission.RECORD_AUDIO)
        assertFalse(SpeechRecognizer.isRecognitionAvailable(rule.activity))
        rule.runOnUiThread {
            val vm = ViewModelProvider(rule.activity)[KitchenViewModel::class.java]
            rule.activity.setContent {
                val density=androidx.compose.ui.platform.LocalDensity.current
                androidx.compose.runtime.CompositionLocalProvider(androidx.compose.ui.platform.LocalDensity provides
                    androidx.compose.ui.unit.Density(density.density,2f)) {
                    DishNestTheme { CookingScreen(Recipe(title="A long recipe title ".repeat(8),
                        steps=listOf("Use the touch controls. ".repeat(20),"Continue with the next step.")),emptyList(),vm) {} }
                }
            }
        }
        rule.onNodeWithText(rule.activity.getString(R.string.ui_tap_to_speak_8e8fa9)).performScrollTo().performClick()
        rule.onNodeWithText(rule.activity.getString(R.string.voice_unavailable)).performScrollTo().assertIsDisplayed()
        rule.onNodeWithText(rule.activity.getString(R.string.next)).performScrollTo().assertIsDisplayed()
        assertNull(Shadows.shadowOf(rule.activity).lastRequestedPermission)
        rule.onNodeWithText(rule.activity.getString(R.string.next)).performClick()
        rule.onNodeWithText("Continue with the next step.").assertIsDisplayed()
        rule.onRoot().captureRoboImage("../artifacts/screens/host-cooking-large-font-dark.png")
    }
}
