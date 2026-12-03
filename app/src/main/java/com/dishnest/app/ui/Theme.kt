package com.dishnest.app.ui

import androidx.compose.material3.*
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

// Semantic tokens stay readable across system theme changes, including dialogs and cards.
val Sage: Color @Composable get() = MaterialTheme.colorScheme.primary
val Ivory: Color @Composable get() = MaterialTheme.colorScheme.background
val Cream: Color @Composable get() = MaterialTheme.colorScheme.secondaryContainer
val Ink: Color @Composable get() = MaterialTheme.colorScheme.onSurface
val Terra: Color @Composable get() = MaterialTheme.colorScheme.secondary
val Muted: Color @Composable get() = MaterialTheme.colorScheme.onSurfaceVariant
val Line: Color @Composable get() = MaterialTheme.colorScheme.outlineVariant

internal val DishNestLight = lightColorScheme(
    primary = Color(0xFF456B59), onPrimary = Color.White,
    primaryContainer = Color(0xFFE5EDE2), onPrimaryContainer = Color(0xFF29312D),
    secondary = Color(0xFF9E5034), onSecondary = Color.White,
    secondaryContainer = Color(0xFFF1E8D8), onSecondaryContainer = Color(0xFF29312D),
    tertiary = Color(0xFF456B59), onTertiary = Color.White,
    tertiaryContainer = Color(0xFFE9EDDF), onTertiaryContainer = Color(0xFF29312D),
    background = Color(0xFFFAF7F0), onBackground = Color(0xFF29312D),
    surface = Color.White, onSurface = Color(0xFF29312D),
    surfaceVariant = Color(0xFFF0F1E9), onSurfaceVariant = Color(0xFF626B62),
    outline = Color(0xFF626B62), outlineVariant = Color(0xFFE4E6DD),
)
internal val DishNestDark = darkColorScheme(
    primary = Color(0xFFA7D4B6), onPrimary = Color(0xFF153823),
    primaryContainer = Color(0xFF294C38), onPrimaryContainer = Color(0xFFC0E4CA),
    secondary = Color(0xFFF1B59B), onSecondary = Color(0xFF522714),
    secondaryContainer = Color(0xFF603822), onSecondaryContainer = Color(0xFFFFD8C8),
    tertiary = Color(0xFFA7D4B6), onTertiary = Color(0xFF153823),
    tertiaryContainer = Color(0xFF293E30), onTertiaryContainer = Color(0xFFE4E9E2),
    background = Color(0xFF141B17), onBackground = Color(0xFFE4E9E2),
    surface = Color(0xFF1C2520), onSurface = Color(0xFFE4E9E2),
    surfaceVariant = Color(0xFF29362D), onSurfaceVariant = Color(0xFFBDC8BE),
    outline = Color(0xFF9BAA9E), outlineVariant = Color(0xFF3F4C43),
)

@Composable
fun DishNestTheme(darkTheme: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (darkTheme) DishNestDark else DishNestLight,
        typography =
            Typography(
                displaySmall =
                    TextStyle(fontFamily = FontFamily.Serif, fontSize = 36.sp, lineHeight = 42.sp),
                headlineLarge =
                    TextStyle(fontFamily = FontFamily.Serif, fontSize = 32.sp, lineHeight = 39.sp),
                headlineMedium =
                    TextStyle(fontFamily = FontFamily.Serif, fontSize = 27.sp, lineHeight = 34.sp),
                titleLarge =
                    TextStyle(fontFamily = FontFamily.Serif, fontSize = 23.sp, lineHeight = 29.sp),
                titleMedium =
                    TextStyle(
                        fontSize = 16.sp,
                        fontWeight = FontWeight.SemiBold,
                        lineHeight = 23.sp,
                    ),
                bodyLarge = TextStyle(fontSize = 16.sp, lineHeight = 25.sp),
                bodyMedium = TextStyle(fontSize = 14.sp, lineHeight = 21.sp),
                labelLarge = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.Medium),
            ),
        content = content,
    )
}
