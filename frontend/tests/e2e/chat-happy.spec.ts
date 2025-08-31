import { test, expect } from '@playwright/test';

test.describe('FactualLM Chat happy path', () => {
  test('answers 3 canonical queries with clickable citations', async ({ page }) => {
    await page.goto('/');

    const ask = async (query: string, expectedAnswer: string) => {
      // Clear any existing input
      const input = page.getByPlaceholder('Ask a question about your documents...');
      await input.clear();
      await input.fill(query);
      
      // Wait for debounce window (400ms) + latency cushion
      await page.waitForTimeout(600);
      
      // Wait for API call to complete and answer to appear
      await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 8000 });
      
      // Verify answer contains expected content
      const answerText = await page.getByTestId('chat-answer').textContent();
      expect(answerText).toContain(expectedAnswer);
      
      // Verify at least one citation appears
      await expect(page.getByTestId('citation-0')).toBeVisible();
      
      // Click through first citation to verify deep linking
      const firstCitation = page.getByTestId('citation-link-0');
      
      // Open citation in new tab to test document viewer routing
      const [newPage] = await Promise.all([
        page.waitForEvent('popup'),
        firstCitation.click()
      ]);
      
      // Verify the URL contains document parameters
      expect(newPage.url()).toMatch(/\/documents\/.+page=\d+/);
      expect(newPage.url()).toMatch(/span_start=\d+/);
      expect(newPage.url()).toMatch(/span_end=\d+/);
      
      await newPage.close();
    };

    // Test the 3 canonical queries from golden fixtures
    await ask('When did the alleged offense occur?', 'March 4, 2024');
    await ask('When was the charging document filed?', 'filed');
    await ask('When was the letter sent?', 'letter');
  });

  test('displays citation hover previews', async ({ page }) => {
    await page.goto('/');

    // Submit a query to get citations
    const input = page.getByPlaceholder('Ask a question about your documents...');
    await input.fill('When did the alleged offense occur?');
    await page.waitForTimeout(600);
    
    // Wait for response
    await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 8000 });
    await expect(page.getByTestId('citation-0')).toBeVisible();
    
    // Hover over citation link to trigger preview
    const citationLink = page.getByTestId('citation-link-0');
    await citationLink.hover();
    
    // Preview should appear after hover delay
    await expect(page.locator('.citation-preview-popup')).toBeVisible({ timeout: 1000 });
    
    // Verify preview contains citation text
    const preview = page.locator('.citation-preview-popup');
    await expect(preview.locator('.citation-preview-text')).toBeVisible();
    
    // Move away to hide preview
    await input.hover();
    await expect(preview).not.toBeVisible({ timeout: 1000 });
  });

  test('supports keyboard navigation for citations', async ({ page }) => {
    await page.goto('/');

    // Submit a query to get citations
    const input = page.getByPlaceholder('Ask a question about your documents...');
    await input.fill('When did the alleged offense occur?');
    await page.waitForTimeout(600);
    
    // Wait for response
    await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 8000 });
    await expect(page.getByTestId('citation-0')).toBeVisible();
    
    // Tab to citation link
    const citationLink = page.getByTestId('citation-link-0');
    await citationLink.focus();
    
    // Verify focus styles are applied
    await expect(citationLink).toBeFocused();
    
    // Press Enter to show preview via keyboard
    await page.keyboard.press('Enter');
    await expect(page.locator('.citation-preview-popup')).toBeVisible({ timeout: 1000 });
    
    // Press Escape to hide preview
    await page.keyboard.press('Escape');
    await expect(page.locator('.citation-preview-popup')).not.toBeVisible({ timeout: 1000 });
  });

  test('handles loading states and error recovery', async ({ page }) => {
    await page.goto('/');

    // Start typing to trigger loading state
    const input = page.getByPlaceholder('Ask a question about your documents...');
    await input.fill('test query');
    
    // Should show loading state briefly
    await expect(page.getByRole('status', { name: /searching/i })).toBeVisible({ timeout: 2000 });
    
    // Should eventually show response or error
    await page.waitForTimeout(8000);
    
    // Either answer appears OR error state with retry button
    try {
      await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 2000 });
    } catch {
      // If error occurred, should have retry button
      await expect(page.getByRole('button', { name: /retry/i })).toBeVisible();
    }
  });

  test('debounces rapid typing', async ({ page }) => {
    await page.goto('/');

    const input = page.getByPlaceholder('Ask a question about your documents...');
    
    // Type rapidly without pausing
    await input.fill('first');
    await input.fill('first query');
    await input.fill('first query that');
    await input.fill('first query that changes');
    
    // Should not submit until debounce window passes
    await page.waitForTimeout(200); // Less than debounce time
    await expect(page.getByRole('status', { name: /searching/i })).not.toBeVisible();
    
    // Wait for full debounce window
    await page.waitForTimeout(500);
    
    // Now should trigger search
    await expect(page.getByRole('status', { name: /searching/i })).toBeVisible({ timeout: 2000 });
  });

  test('reasoning graph supports keyboard navigation', async ({ page }) => {
    await page.goto('/');

    // Submit query to get reasoning graph
    const input = page.getByPlaceholder('Ask a question about your documents...');
    await input.fill('When was the charging document filed?');
    await page.waitForTimeout(600);
    
    // Wait for response with reasoning graph
    await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 8000 });
    
    // Check reasoning graph is visible
    const graphContainer = page.getByRole('navigation', { name: /reasoning graph/i });
    await expect(graphContainer).toBeVisible();
    
    // Tab to first graph node
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab'); // Skip past citations to reach graph
    
    // First node should be focused
    const firstNode = page.getByRole('button', { name: /passage:/i }).first();
    await expect(firstNode).toBeFocused();
    
    // Arrow right to move to next node
    await page.keyboard.press('ArrowRight');
    const secondNode = page.getByRole('button', { name: /passage:/i }).nth(1);
    await expect(secondNode).toBeFocused();
    
    // Arrow down to move to next layer (fact nodes)
    await page.keyboard.press('ArrowDown');
    const factNode = page.getByRole('button', { name: /fact:/i }).first();
    await expect(factNode).toBeFocused();
    
    // Go back to passage node
    await page.keyboard.press('ArrowUp');
    await expect(firstNode).toBeFocused();
    
    // Press Enter on passage node to open citation
    const [newPage] = await Promise.all([
      page.waitForEvent('popup'),
      page.keyboard.press('Enter')
    ]);
    
    // Verify document viewer opened
    expect(newPage.url()).toMatch(/\/documents\/.+/);
    await newPage.close();
  });

  test('reasoning graph is accessible with screen readers', async ({ page }) => {
    await page.goto('/');

    // Submit query to get reasoning graph
    const input = page.getByPlaceholder('Ask a question about your documents...');
    await input.fill('When did the alleged offense occur?');
    await page.waitForTimeout(600);
    
    // Wait for response
    await expect(page.getByTestId('chat-answer')).toBeVisible({ timeout: 8000 });
    
    // Graph should have proper ARIA attributes
    const graphContainer = page.getByRole('navigation', { name: /reasoning graph/i });
    await expect(graphContainer).toBeVisible();
    await expect(graphContainer).toHaveAttribute('aria-live', 'polite');
    
    // Nodes should have descriptive labels
    const passageNodes = page.getByRole('button', { name: /passage:/i });
    const nodeCount = await passageNodes.count();
    expect(nodeCount).toBeGreaterThan(0);
    
    // Each node should be keyboard accessible
    for (let i = 0; i < Math.min(nodeCount, 3); i++) {
      const node = passageNodes.nth(i);
      const label = await node.getAttribute('aria-label');
      expect(label).toMatch(/^(passage|fact|event):/i);
    }
  });
});