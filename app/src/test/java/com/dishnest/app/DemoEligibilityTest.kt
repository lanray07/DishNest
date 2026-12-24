package com.dishnest.app

import com.dishnest.app.data.demoEligible
import com.dishnest.app.domain.*
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DemoEligibilityTest {
    @Test fun onlyEmptyKitchensCanLoadDemo() {
        val none = emptyList<Nothing>()
        assertTrue(demoEligible(none, none, none, none, none))
        assertFalse(demoEligible(listOf(Recipe()), none, none, none, none))
        assertFalse(demoEligible(none, listOf(PantryItem(name = "Rice")), none, none, none))
        val otherPlan = Meal(date = "2030-01-01", slot = "Dinner", recipeId = "r", planId = "other")
        assertFalse(demoEligible(none, none, listOf(otherPlan), none, none))
        assertFalse(demoEligible(none, none, none, listOf(ShoppingItem(name = "Tea")), none))
        val template = PlanTemplate(name = "Week", meals = none)
        assertFalse(demoEligible(none, none, none, none, listOf(template)))
    }
}
