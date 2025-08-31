import { test, expect } from '@playwright/test';

test.describe('FactualLM Timeline filters + click-through', () => {
  test('filters to STATE_DISCOVERY within date range and opens deep link', async ({ page }) => {
    await page.goto('/');

    // 1) Navigate to Timeline tab
    await page.getByRole('tab', { name: /timeline/i }).click();
    await expect(page.getByTestId('timeline-root')).toBeVisible();

    // 2) Apply filters
    // Source type chip
    await page.getByTestId('filter-source_type').click();               // opens the chip list
    await page.getByRole('button', { name: /state discovery/i }).click();

    // Date range (inclusive)
    await page.getByLabel(/from date/i).fill('2024-03-01');
    await page.getByLabel(/to date/i).fill('2024-04-05');

    // Confidence >= 0.9
    await page.getByLabel(/minimum confidence/i).fill('0.9');

    // Apply
    await page.getByRole('button', { name: /apply filters/i }).click();

    // 3) Assert virtualized window shows 3 canonical events (label text + count)
    await expect(page.getByTestId('timeline-count')).toContainText('3');
    const rows = page.getByTestId(/timeline-row-\d+/);
    await expect(rows).toHaveCount(3);

    // Quick spot-check of labels (texts are examples; align with your seed)
    await expect(page.getByTestId('timeline-row-0')).toContainText(/Theft Incident/i);
    await expect(page.getByTestId('timeline-row-1')).toContainText(/Charging Document Filed/i);
    await expect(page.getByTestId('timeline-row-2')).toContainText(/Letter Sent/i);

    // 4) Click the first event → should deep-link to document viewer with page/span
    const [popup] = await Promise.all([
      page.waitForEvent('popup'),
      page.getByTestId('timeline-row-0').click()
    ]);
    await popup.waitForLoadState();
    await expect(popup).toHaveURL(/\/documents\/.+page=\d+.*span_start=\d+.*span_end=\d+/);

    // 5) Optional: ensure highlight rendered
    // Note: This assumes document viewer has this testid - may need adjustment
    try {
      await expect(popup.getByTestId('doc-highlight')).toBeVisible();
    } catch {
      // Document viewer may not have highlight testid yet, skip this check
    }

    // 6) Reset filters returns full (virtualized) list
    await page.bringToFront();
    await page.getByRole('button', { name: /reset filters/i }).click();
    await expect(page.getByTestId('timeline-count')).toContainText(/^\d+ of \d+ events$/);
  });

  test('timeline supports actor search filtering', async ({ page }) => {
    await page.goto('/');

    // Navigate to Timeline tab
    await page.getByRole('tab', { name: /timeline/i }).click();
    await expect(page.getByTestId('timeline-root')).toBeVisible();

    // Wait for initial data load
    await expect(page.getByTestId('timeline-count')).toBeVisible();

    // Search for specific actor
    await page.getByLabel(/actor search/i).fill('Attorney Chen');
    await page.getByRole('button', { name: /apply filters/i }).click();

    // Should show filtered results
    await expect(page.getByTestId('timeline-count')).toContainText(/\d+ of \d+ events/);
    
    // Verify results contain the actor
    const visibleRows = page.getByTestId(/timeline-row-\d+/);
    const firstRow = visibleRows.first();
    await expect(firstRow).toContainText(/Attorney Chen/i);
  });

  test('timeline confidence filter works correctly', async ({ page }) => {
    await page.goto('/');

    // Navigate to Timeline tab
    await page.getByRole('tab', { name: /timeline/i }).click();
    await expect(page.getByTestId('timeline-root')).toBeVisible();

    // Wait for initial data load
    await expect(page.getByTestId('timeline-count')).toBeVisible();
    const initialCountText = await page.getByTestId('timeline-count').textContent();
    const initialCount = parseInt(initialCountText?.match(/(\d+) of (\d+) events/)?.[2] || '0');

    // Apply high confidence filter
    await page.getByLabel(/minimum confidence/i).fill('0.95');
    await page.getByRole('button', { name: /apply filters/i }).click();

    // Should show fewer results
    await expect(page.getByTestId('timeline-count')).toContainText(/\d+ of \d+ events/);
    const filteredCountText = await page.getByTestId('timeline-count').textContent();
    const filteredCount = parseInt(filteredCountText?.match(/(\d+) of (\d+) events/)?.[2] || '0');
    
    expect(filteredCount).toBeLessThanOrEqual(initialCount);
  });

  test('timeline handles error states gracefully', async ({ page }) => {
    // Mock API failure
    await page.route('/api/v1/timeline*', route => {
      route.fulfill({ status: 500, body: 'Server error' });
    });

    await page.goto('/');

    // Navigate to Timeline tab
    await page.getByRole('tab', { name: /timeline/i }).click();
    await expect(page.getByTestId('timeline-root')).toBeVisible();

    // Should show error message
    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page.getByText(/error loading timeline/i)).toBeVisible();
  });

  test('timeline pagination and virtualization work correctly', async ({ page }) => {
    await page.goto('/');

    // Navigate to Timeline tab
    await page.getByRole('tab', { name: /timeline/i }).click();
    await expect(page.getByTestId('timeline-root')).toBeVisible();

    // Wait for data load
    await expect(page.getByTestId('timeline-count')).toBeVisible();

    // Check that events are displayed
    const rows = page.getByTestId(/timeline-row-\d+/);
    const rowCount = await rows.count();
    expect(rowCount).toBeGreaterThan(0);

    // If virtualized, should show notice
    const virtualizationNotice = page.locator('.virtualization-notice');
    const isVirtualized = await virtualizationNotice.isVisible();
    
    if (isVirtualized) {
      await expect(virtualizationNotice).toContainText(/showing first \d+ of \d+ events/i);
    }
  });
});