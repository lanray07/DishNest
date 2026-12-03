package com.dishnest.app

import android.content.Context
import android.content.res.Configuration
import com.dishnest.app.data.RecipeImport
import com.dishnest.app.domain.*
import com.dishnest.app.ui.*
import java.util.Locale
import org.junit.Assert.*

/** The same checks run on host resources and the real Fire resource/number-format runtime. */
object RuntimeLocalizationChecks {
    fun allLocales(context: Context) {
        val locales = com.dishnest.app.platform.AppLanguages.choices.keys
        val privateText = "My recipe · وصفتي · मेरी रेसिपी"
        for (tag in locales) {
            val resources = context.createConfigurationContext(Configuration(context.resources.configuration).apply {
                setLocale(Locale.forLanguageTag(tag))
            }).resources
            val trialWords = mapOf(
                "en-GB" to "free trial", "en-US" to "free trial", "de" to "kostenlose Testphase",
                "es" to "periodo de prueba gratuito", "fr" to "période d’essai gratuite",
                "it" to "periodo di prova gratuito", "nl" to "gratis proefperiode",
                "pl" to "bezpłatnego okresu próbnego", "pt-BR" to "período de teste gratuito",
                "pt-PT" to "período experimental gratuito", "ar" to "فترة تجربة مجانية",
                "hi" to "मुफ़्त परीक्षण अवधि", "ja" to "無料体験期間", "ko" to "무료 체험",
                "zh-Hans" to "免费试用期", "zh-Hant" to "免費試用期", "tr" to "ücretsiz deneme süresi",
                "id" to "masa uji coba gratis", "sv" to "kostnadsfri provperiod",
            )
            for (resourceId in listOf(R.string.premium_terms, R.string.ui_no_store_prices_free_trials_or_p_dbbbec)) {
                val billingTerms = resources.getString(resourceId)
                assertTrue("$tag trial-period context", billingTerms.contains(trialWords.getValue(tag)))
                assertTrue("$tag store name", billingTerms.contains("Amazon"))
                assertTrue("$tag app name", billingTerms.contains("DishNest"))
                for (courtWord in listOf("Gerichtsverhandlung", "processo", "proces beloofd", "duruşma", "rättegång")) {
                    assertFalse("$tag mistranslated trial", billingTerms.contains(courtWord, ignoreCase = true))
                }
            }
            for (problem in KitchenProblem.entries) {
                val message = resources.kitchenFailure(KitchenFailure(problem))
                assertTrue("$tag/$problem", message.isNotBlank())
                assertFalse(message.contains(problem.name))
            }
            val secret = "provider://private-record/token=must-never-be-shown"
            assertEquals(resources.getString(R.string.error_action_retry), resources.kitchenFailure(IllegalStateException(secret)))
            assertFalse(resources.kitchenFailure(IllegalStateException(secret)).contains(secret))
            assertEquals(privateText, resources.shoppingCategory(privateText))
            assertEquals(privateText, resources.difficulty(privateText))
            assertEquals(resources.getString(R.string.category_produce), resources.shoppingCategory("Fruit & vegetables"))
            assertEquals(resources.getString(R.string.difficulty_easy), resources.difficulty("Easy"))
            assertEquals(resources.getString(R.string.amount_unspecified), resources.amount(null, "g"))
            val locale = resources.configuration.locales[0]
            val expectedNumber = java.text.NumberFormat.getIntegerInstance(locale).apply { isGroupingUsed = false }.format(1234)
            assertEquals(tag, expectedNumber, resources.number(1234))
            val numericDate = resources.calendarDate(java.time.LocalDate.of(2030, 12, 23), "d/M/yyyy")
            if (tag == "ar") {
                assertEquals("١٢٣٤", resources.number(1234))
                assertEquals("٢٣/١٢/٢٠٣٠", numericDate)
            }
            assertTrue(tag, numericDate.isNotBlank())
            val duplicate = resources.getString(R.string.recipe_copy_title, privateText)
            assertTrue(tag, duplicate.contains(privateText))
            assertEquals(tag, 1, Regex(Regex.escape(privateText)).findAll(duplicate).count())
            if (!tag.startsWith("en")) assertFalse(tag, duplicate.contains("(copy)"))
            assertEquals(tag, "my date · تاريخ", resources.storedDate("my date · تاريخ"))
            assertEquals(tag, "2030-13-01", resources.storedDate("2030-13-01"))
            val displayDate = resources.storedDate("2030-12-23")
            assertFalse(tag, displayDate == "2030-12-23")
            if (tag == "ar") {
                assertTrue(displayDate.contains("٢٣"))
                assertTrue(displayDate.contains("٢٠٣٠"))
                assertFalse(displayDate.contains("2030"))
                assertEquals(privateText + " (نسخة)", duplicate)
            }
            val recipe = Recipe(title = privateText, servings = 3, ingredients = listOf(Ingredient("lentils", 200.0, "g")),
                steps = listOf("Keep my own words · اخلط"), notes = "My private note")
            val exported = recipeText(recipe, resources)
            assertTrue(exported.contains(resources.getString(R.string.method_heading)))
            assertTrue(exported.contains(resources.getString(R.string.ui_ingredients_87675d)))
            assertTrue(exported.contains(recipe.notes))
            val restored = RecipeImport.text(exported)
            assertEquals(tag, privateText, restored.title)
            assertEquals("$tag ingredient section", 1, restored.ingredients.size)
            assertEquals(tag, "lentils", restored.ingredients.single().name)
            assertEquals(tag, 200.0, restored.ingredients.single().quantity!!, 0.0)
            assertEquals(tag, "g", restored.ingredients.single().unit)
            assertTrue(tag, restored.steps.first().contains(recipe.steps.single()))
            val shopping = shoppingText(listOf(ShoppingItem(name = privateText, quantity = null, category = "Other")), resources)
            assertTrue(shopping.contains(resources.getString(R.string.category_other)))
            assertTrue(shopping.contains(resources.getString(R.string.amount_unspecified)))
            assertTrue(shopping.contains(privateText))
        }
    }

    fun resourceLocaleWinsOverProcessLocale(context: Context) {
        val previous = Locale.getDefault()
        try {
            Locale.setDefault(Locale.US)
            val resources = context.createConfigurationContext(Configuration(context.resources.configuration).apply {
                setLocale(Locale.GERMAN)
            }).resources
            assertEquals("1,5 g", resources.amount(1.5, "g"))
            assertEquals("1,5 MyCup", resources.amount(1.5, "MyCup"))
            assertEquals("1,5 tsp", resources.amount(1.5, "tsp", canonicalUnit = true))
        } finally { Locale.setDefault(previous) }
    }
}
