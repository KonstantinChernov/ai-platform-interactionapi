Task 028 - Platform Frontend: Build Interactions page (table + filters)

Goal
Implement the Interactions list page for the platform frontend, including a data table and filter bar, wired to the existing Interactions API and matching Figma mockups.

Scope
- Develop the Interactions list page component.
- Integrate with the existing src/features/interactions/api/ client/hooks to fetch interaction data.
- Implement the UI layout, including a data table, toolbar, and filter bar, according to Figma.
- Display interaction data in the table with support for sorting and pagination (if applicable per Figma/API).
- Implement filters as specified in Figma, ensuring they update API queries and table results.
- Synchronize filter state with URL search parameters.
- Handle UI states: loading (skeleton/spinner), empty results, and error (with retry).
- Ensure responsiveness for small laptop screens.
- Prepare for integration with an Interaction details modal/bottomsheet (from a related ticket).

Requirements
- The page's UI (layout, spacing, components, states) must precisely match the provided Figma mockups.
- Data fetching must utilize the existing Interactions API client/hooks; no new API endpoints are to be created or modified.
- The data table must render rows and columns as per Figma.
- Sorting and pagination should be supported if present in Figma designs or the existing API contract.
- Filter types, default values, and reset/clear behavior must be implemented exactly as specified in Figma.
- Filter state must be reflected in the URL's search parameters for persistence on refresh and shareability.
- Invalid URL search parameters must be validated and normalized to safe default values.
- Loading, empty results, and error states (with retry functionality) must be implemented per Figma designs.
- The page must function correctly and be visually acceptable on small laptop screens.
- The implementation must not introduce any console errors.
- Tests should not make real network calls; API interactions must be mocked.

Deliverables
- New frontend page/component(s) for the Interactions list.
- Implementation of the data table with interaction data.
- Implementation of the filter bar with all specified filter types.
- Logic for managing UI states (loading, empty, error).
- Logic for URL search parameter synchronization and validation.
- Unit and/or integration tests covering the page's functionality and UI states.
- Plan saved to .cursor/plans/028-platform-frontend-interactions-page.md before implementation.

Verification
- The implemented page visually matches the Figma mockups for layout, spacing, and all specified states (loading, empty, error, success).
- Applying filters correctly updates the displayed table results and the URL search parameters.
- Refreshing the page with active filters preserves the applied filters via the URL.
- No console errors are reported in the browser's developer console.
- All unit and integration tests pass, specifically covering:
    - Correct rendering and behavior for loading, error, empty, and success states.
    - At least one accessibility assertion (e.g., correct ARIA roles/labels).
    - Validation and normalization of URL search parameters and their impact on the UI.
- npm run lint and npm run build commands execute successfully.

Jira Ticket: https://spaceneobank.atlassian.net/browse/AIPL-178