# Query layer

SQL for dashboard and analytical workflows belongs in this directory, separated by domain (overview, teams, players, bowling, batting and matchups). Page renderers in `views/` should call query functions rather than embed SQL. Existing dashboard SQL is being extracted without changing metric definitions.
