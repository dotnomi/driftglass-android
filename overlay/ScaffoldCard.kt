package net.thunderbird.components.ui.bolt.template

import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import net.thunderbird.components.ui.bolt.atom.Surface
import net.thunderbird.components.ui.bolt.theme.BoltTheme

@Composable
internal fun ScaffoldCard(
    padding: PaddingValues,
    content: @Composable (PaddingValues) -> Unit,
) {
    Surface(
        color = BoltTheme.colors.surface,
        shape = RoundedCornerShape(22.dp),
        modifier = Modifier
            .fillMaxSize()
            .padding(padding)
            .consumeWindowInsets(padding)
            .padding(start = 8.dp, end = 8.dp, bottom = 8.dp),
    ) {
        content(PaddingValues())
    }
}
