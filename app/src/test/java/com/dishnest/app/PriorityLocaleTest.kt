package com.dishnest.app

import com.dishnest.app.data.RecipeImport
import com.dishnest.app.domain.*
import org.junit.Assert.*
import org.junit.Test

class PriorityLocaleTest {
    @Test fun completeCookingCommandsAndCjkTimerOrderWorkInEveryNewLocale() {
        val phrases = mapOf(
            "ja" to listOf("次の手順", "前の手順", "調理を始める", "材料", "調理を終了", "残り時間", "タイマーを一時停止", "５分タイマー"),
            "ko" to listOf("다음 단계", "이전 단계", "요리 시작", "재료", "요리 종료", "남은 시간", "타이머 일시 정지", "5분 타이머"),
            "zh-Hans" to listOf("下一步", "上一步", "开始烹饪", "食材", "结束烹饪", "剩余时间", "暂停计时器", "计时器５分钟"),
            "zh-Hant" to listOf("下一步", "上一步", "開始烹飪", "食材", "結束烹飪", "剩餘時間", "暫停計時器", "５分鐘計時器"),
            "tr" to listOf("SONRAKİ ADIM", "önceki adım", "pişirmeye başla", "malzemeler", "pişirmeyi bitir", "kalan süre", "zamanlayıcıyı duraklat", "zamanlayıcı 5 dakika"),
            "id" to listOf("langkah berikutnya", "langkah sebelumnya", "mulai memasak", "bahan", "selesai memasak", "sisa waktu", "jeda timer", "pengatur waktu 5 menit"),
            "sv" to listOf("nästa steg", "föregående steg", "börja laga mat", "ingredienser", "avsluta matlagningen", "återstående tid", "pausa timern", "timer 5 minuter"),
        )
        val expected = listOf(VoiceCommand.Next, VoiceCommand.Previous, VoiceCommand.Repeat, VoiceCommand.Ingredients,
            VoiceCommand.Finish, VoiceCommand.TimeLeft, VoiceCommand.Pause, VoiceCommand.Timer(300))
        phrases.forEach { (locale, commands) -> commands.forEachIndexed { n, text ->
            assertEquals("$locale: $text", expected[n], VoiceParser.parse(text, locale))
        } }
        assertEquals(VoiceCommand.Timer(30), VoiceParser.parse("タイマー　３０　秒。", "ja"))
        assertEquals(VoiceCommand.Timer(30), VoiceParser.parse("30초 타이머", "ko"))
        assertEquals(VoiceCommand.Unknown, VoiceParser.parse("不要下一步", "zh-Hans"))
        assertEquals(VoiceCommand.Unknown, VoiceParser.parse("タイマー 1.5 分", "ja"))
        assertEquals(VoiceCommand.Unknown, VoiceParser.parse("计时器1441分钟", "zh-Hans"))
    }

    @Test fun quantityQuestionsPreserveTheIngredientAndDoNotRunOnFragments() {
        val questions = mapOf("ja" to ("小麦粉はどのくらい必要？" to "小麦粉"), "ko" to ("밀가루 얼마나 필요해요?" to "밀가루"),
            "zh-Hans" to ("需要多少面粉？" to "面粉"), "zh-Hant" to ("需要多少麵粉？" to "麵粉"),
            "tr" to ("Ne kadar un gerekiyor?" to "un"), "id" to ("Berapa banyak tepung yang dibutuhkan?" to "tepung"),
            "sv" to ("Hur mycket mjöl behöver jag?" to "mjöl"))
        questions.forEach { (locale, item) -> assertEquals(locale, VoiceCommand.Quantity(item.second), VoiceParser.parse(item.first, locale)) }
    }

    @Test fun pastedHeadingsAndMetricAliasesPreserveAuthoredContent() {
        val headings = listOf("材料" to "作り方", "재료" to "조리법", "食材" to "步骤", "食材" to "步驟",
            "Malzemeler" to "Hazırlanışı", "Bahan-bahan" to "Cara membuat", "Ingredienser" to "Gör så här")
        headings.forEach { (ingredients, method) ->
            val recipe = RecipeImport.text("My original title\n$ingredients：\n200 g My ingredient\n$method：\nMy original step")
            assertEquals("My original title", recipe.title)
            assertEquals("My ingredient", recipe.ingredients.single().name)
            assertEquals(listOf("My original step"), recipe.steps)
        }
        mapOf("グラム" to "g", "그램" to "g", "公克" to "g", "公斤" to "kg", "毫升" to "ml",
            "毫公升" to "ml", "miligram" to "mg", "mililiter" to "ml", "ｋｇ" to "kg").forEach { (word, code) ->
            assertEquals(word, code, Ingredients.unit(word))
        }
        assertEquals(250.0, QuantityNumbers.decimal("２５０")!!,0.0)
        assertEquals(1.5, QuantityNumbers.decimal("１．５")!!,0.0)
        assertEquals(0.5, QuantityNumbers.ingredient("１／２")!!,0.0)
        assertNull(QuantityNumbers.decimal("1,500"))
        assertEquals("Unknown measure", Ingredients.unit("Unknown measure").replaceFirstChar { it.uppercase() })
        assertEquals("小麦粉", Ingredients.parse("２００　グラム　小麦粉").name)
        assertEquals("g", Ingredients.parse("２００　グラム　小麦粉").unit)
    }

    @Test fun categoriesRecognizeCommonNewLocaleWordsWithoutEnglishSubstrings() {
        listOf("牛乳", "우유", "鸡蛋", "雞蛋", "SÜT", "susu", "mjölk").forEach { assertEquals(it, "Dairy & eggs", Ingredients.category(it)) }
        listOf("トマト", "토마토", "番茄", "domates", "tomat", "tomater", "eggplant").forEach { assertEquals(it, "Fruit & vegetables", Ingredients.category(it)) }
        assertEquals("Other", Ingredients.category("salted caramel"))
        assertEquals("Other", Ingredients.category("my private ingredient"))
        assertFalse(Ingredients.compatible("cup", "g"))
    }
}
