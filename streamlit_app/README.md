# Streamlit application

- `app.py`: minimal application entry point and page router.
- `common.py`: shared styling, database bootstrap, navigation, global filters and formatting.
- `pages/`: independent Overview, Team Analysis and Player Analysis implementations.
- `components/`: reusable chart, KPI and page-layout components.
- `services/`: central read-only DuckDB access.
- `styles/`: shared visual theme resources.

Keep page-specific SQL and presentation in its page module. Reusable presentation belongs in components; database access belongs in services. Analytical development and metric validation take place in notebooks before agreed logic is promoted into the application.
