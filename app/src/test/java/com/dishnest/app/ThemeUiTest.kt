package com.dishnest.app

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.activity.compose.setContent
import com.dishnest.app.ui.*
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.annotation.LooperMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@LooperMode(LooperMode.Mode.PAUSED)
@Config(sdk = [35], qualifiers = "w1280dp-h800dp-land-mdpi", application = DishNestApp::class)
class ThemeUiTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()
    private fun contrast(a: Color, b: Color): Double {
        val x = a.luminance().toDouble(); val y = b.luminance().toDouble()
        return (maxOf(x, y) + 0.05) / (minOf(x, y) + 0.05)
    }
    @Test fun textAndActionPairsMeetContrastInBothPalettes() {
        for (palette in listOf(DishNestLight, DishNestDark)) {
            for ((text, background) in listOf(palette.onSurface to palette.surface, palette.onBackground to palette.background,
                palette.onSurfaceVariant to palette.surface, palette.onSurfaceVariant to palette.surfaceVariant,
                palette.onPrimary to palette.primary, palette.onSecondary to palette.secondary,
                palette.onPrimaryContainer to palette.primaryContainer, palette.onSecondaryContainer to palette.secondaryContainer)) {
                assertTrue("Text/action contrast ${contrast(text, background)}", contrast(text, background) >= 4.5)
            }
        }
    }
    private fun systemTheme(dark: Boolean, name: String) {
        rule.waitForIdle()
        rule.onRoot().captureRoboImage("../artifacts/screens/host-theme-$name-kitchen.png")
        rule.onNodeWithContentDescription(rule.activity.getString(R.string.copy_74a883a037)).performClick()
        rule.waitForIdle()
        rule.onRoot().captureRoboImage("../artifacts/screens/host-theme-$name-settings.png")
        rule.runOnUiThread {
            rule.activity.setContent { DishNestTheme {
                assertEquals(if (dark) DishNestDark.background else DishNestLight.background, MaterialTheme.colorScheme.background)
                assertEquals(MaterialTheme.colorScheme.onSurface, Ink)
                assertEquals(MaterialTheme.colorScheme.onSurfaceVariant, Muted)
                Surface { Text("Theme verification") }
            } }
        }
        rule.onNodeWithText("Theme verification").assertIsDisplayed()
    }
    @Test @Config(qualifiers = "w1280dp-h800dp-land-night-mdpi") fun followsDarkSystemTheme() = systemTheme(true, "dark")
    @Test @Config(qualifiers = "w1280dp-h800dp-land-notnight-mdpi") fun followsLightSystemTheme() = systemTheme(false, "light")
}
