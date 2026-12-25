"""Temporary frontend preview data for ArenaHub public pages.

These structured dictionaries mirror the planned Django ORM models so every
template, component partial, filter, and detail view integrates cleanly with
real database models in upcoming backend phases without template rewrites.
"""

from django.templatetags.static import static

GAMES = [
    {
        "slug": "valorant",
        "name": "Valorant",
        "short_name": "VAL",
        "genre": "Tactical FPS",
        "platform": "PC",
        "team_size": "5v5",
        "developer": "Riot Games",
        "accent": "#ef4444",
        "icon_class": "bi-crosshair",
        "cover_image": "images/games/valorant.svg",
        "banner_image": "images/banners/valorant-banner.svg",
        "active_tournaments_count": 2,
        "registered_teams_count": 25,
        "formats": ["Single Elimination", "Double Elimination", "Swiss System"],
        "summary": (
            "Precision 5v5 character-based tactical shooter tournaments featuring "
            "draft vetoes, map pools, and round-differential tiebreakers."
        ),
        "description": (
            "ArenaHub supports full competitive Valorant circuits ranging from open "
            "community cups to multi-stage invitational splits. Organizers can publish "
            "map veto rules, check-in windows, and live bracket progression across "
            "standard 5v5 competitive rulesets."
        ),
    },
    {
        "slug": "cs2",
        "name": "Counter-Strike 2",
        "short_name": "CS2",
        "genre": "Tactical FPS",
        "platform": "PC",
        "team_size": "5v5",
        "developer": "Valve",
        "accent": "#f59e0b",
        "icon_class": "bi-bullseye",
        "cover_image": "images/games/cs2.svg",
        "banner_image": "images/banners/cs2-banner.svg",
        "active_tournaments_count": 2,
        "registered_teams_count": 38,
        "formats": ["Single Elimination", "Double Elimination", "Round-Robin Groups"],
        "summary": (
            "Structured 5v5 competitive Counter-Strike 2 brackets and fast-paced "
            "2v2 Wingman events with overtime and map-veto standards."
        ),
        "description": (
            "Host MR12 Counter-Strike 2 tournaments with configurable rosters, coach "
            "slots, active duty map pools, and server check-in coordination. Built for "
            "both grassroots weekend cups and seasonal league splits."
        ),
    },
    {
        "slug": "dota-2",
        "name": "Dota 2",
        "short_name": "DOTA",
        "genre": "MOBA",
        "platform": "PC",
        "team_size": "5v5",
        "developer": "Valve",
        "accent": "#ef4444",
        "icon_class": "bi-shield-shaded",
        "cover_image": "images/games/dota-2.svg",
        "banner_image": "images/banners/dota-2-banner.svg",
        "active_tournaments_count": 1,
        "registered_teams_count": 14,
        "formats": ["Double Elimination", "Group Stage + Playoffs"],
        "summary": (
            "Captain's Mode 5v5 Dota 2 leagues and weekend invitationals with "
            "group-stage standings and upper/lower bracket playoffs."
        ),
        "description": (
            "Manage multi-day Dota 2 events with lobby ID reporting, hero draft "
            "tracking, group-stage tiebreakers, and transparent prize distribution "
            "across top-finishing rosters."
        ),
    },
    {
        "slug": "league-of-legends",
        "name": "League of Legends",
        "short_name": "LOL",
        "genre": "MOBA",
        "platform": "PC",
        "team_size": "5v5",
        "developer": "Riot Games",
        "accent": "#eab308",
        "icon_class": "bi-trophy",
        "cover_image": "images/games/league-of-legends.svg",
        "banner_image": "images/banners/league-of-legends-banner.svg",
        "active_tournaments_count": 1,
        "registered_teams_count": 8,
        "formats": ["Swiss System", "Single Elimination", "Best-of-3 Playoffs"],
        "summary": (
            "Summoner's Rift 5v5 Draft Pick tournaments built for amateur squads, "
            "collegiate conferences, and regional rivalries."
        ),
        "description": (
            "Run streamlined League of Legends brackets with tournament-code lobby "
            "workflows, best-of-series scheduling, and automated standings tables "
            "for group and Swiss stages."
        ),
    },
    {
        "slug": "ea-fc-25",
        "name": "EA Sports FC 25",
        "short_name": "FC25",
        "genre": "Sports",
        "platform": "Cross-Platform",
        "team_size": "1v1",
        "developer": "EA Sports",
        "accent": "#10b981",
        "icon_class": "bi-dribbble",
        "cover_image": "images/games/ea-fc-25.svg",
        "banner_image": "images/banners/ea-fc-25-banner.svg",
        "active_tournaments_count": 1,
        "registered_teams_count": 46,
        "formats": ["Single Elimination", "Swiss Ladder", "League Table"],
        "summary": (
            "High-tempo 1v1 football competitions across PlayStation, Xbox, and PC "
            "with verified match scorecards and rapid bracket turnaround."
        ),
        "description": (
            "Built for high-volume solo brackets and seasonal ladders in EA Sports FC 25. "
            "Includes clear match deadlines, screenshot result confirmation, and "
            "head-to-head tiebreaker rules."
        ),
    },
    {
        "slug": "rocket-league",
        "name": "Rocket League",
        "short_name": "RL",
        "genre": "Vehicular Esports",
        "platform": "Cross-Platform",
        "team_size": "3v3",
        "developer": "Psyonix",
        "accent": "#38bdf8",
        "icon_class": "bi-lightning-charge",
        "cover_image": "images/games/rocket-league.svg",
        "banner_image": "images/banners/rocket-league-banner.svg",
        "active_tournaments_count": 2,
        "registered_teams_count": 16,
        "formats": ["Double Elimination", "Best-of-5 Series", "Round-Robin"],
        "summary": (
            "Cross-platform 3v3 soccar brackets with best-of-5 series pacing, "
            "private lobby setup, and instant bracket advancement."
        ),
        "description": (
            "From regional spotlights to seasonal velocity cups, ArenaHub keeps "
            "Rocket League rosters organized across PC and console competitors with "
            "clear check-in schedules and match reporting."
        ),
    },
]

ORGANIZATIONS = [
    {
        "slug": "apex-esports-circuit",
        "name": "Apex Esports Circuit",
        "short_name": "AEC",
        "is_verified": True,
        "tier": "Verified Organizer",
        "region": "South Asia & Global",
        "founded_year": 2022,
        "logo": "images/orgs/apex.svg",
        "tagline": "Premier seasonal circuits for tactical FPS and cross-platform rosters.",
        "description": (
            "Apex Esports Circuit operates structured seasonal leagues and open "
            "qualifiers with broadcast-ready playoff brackets, dedicated match admins, "
            "and transparent prize pool payouts across South Asia and international regions."
        ),
        "website": "https://arenahub.example.com/orgs/apex-esports-circuit",
        "discord_handle": "apexcircuit",
        "email": "ops@apexcircuit.arenahub.test",
        "events_hosted_count": 12,
        "total_prize_distributed": "$28,500",
        "featured_tournaments": ["valorant-champions-circuit-winter-split"],
    },
    {
        "slug": "vanguard-gaming-league",
        "name": "Vanguard Gaming League",
        "short_name": "VGL",
        "is_verified": True,
        "tier": "Verified Organizer",
        "region": "Europe & International",
        "founded_year": 2021,
        "logo": "images/orgs/vanguard.svg",
        "tagline": "Competitive Counter-Strike and Dota 2 brackets run with pro-grade standards.",
        "description": (
            "Vanguard Gaming League delivers consistent weekly cups and quarterly "
            "invitational championships with clear competitive rulebooks, anti-cheat "
            "verification, and punctual bracket administration."
        ),
        "website": "https://arenahub.example.com/orgs/vanguard-gaming-league",
        "discord_handle": "vanguardleague",
        "email": "tournaments@vanguardleague.arenahub.test",
        "events_hosted_count": 9,
        "total_prize_distributed": "$21,200",
        "featured_tournaments": ["cs2-tactical-masters-open"],
    },
    {
        "slug": "nova-competitive",
        "name": "Nova Competitive",
        "short_name": "NOVA",
        "is_verified": True,
        "tier": "Verified Organizer",
        "region": "Global",
        "founded_year": 2023,
        "logo": "images/orgs/nova.svg",
        "tagline": "Multi-game MOBA and invitational esports series for rising talent.",
        "description": (
            "Nova Competitive bridges grassroots rosters and semi-professional teams "
            "through well-paced weekend tournaments, clear seeding criteria, and "
            "multi-stage double-elimination brackets."
        ),
        "website": "https://arenahub.example.com/orgs/nova-competitive",
        "discord_handle": "novacompetitive",
        "email": "hello@novacompetitive.arenahub.test",
        "events_hosted_count": 15,
        "total_prize_distributed": "$34,000",
        "featured_tournaments": ["dota-2-sovereign-cup"],
    },
    {
        "slug": "ironclad-tournaments",
        "name": "Ironclad Tournaments",
        "short_name": "IRON",
        "is_verified": True,
        "tier": "Verified Organizer",
        "region": "MENA & Asia",
        "founded_year": 2022,
        "logo": "images/orgs/ironclad.svg",
        "tagline": "High-integrity tactical brackets and midnight rivalry series.",
        "description": (
            "Ironclad Tournaments focuses on punctual match operations, fair dispute "
            "resolution, and accessible evening schedules tailored to university and "
            "working competitive squads."
        ),
        "website": "https://arenahub.example.com/orgs/ironclad-tournaments",
        "discord_handle": "ironcladops",
        "email": "support@ironclad.arenahub.test",
        "events_hosted_count": 7,
        "total_prize_distributed": "$11,800",
        "featured_tournaments": ["league-of-legends-rift-rivals"],
    },
    {
        "slug": "titan-arena-series",
        "name": "Titan Arena Series",
        "short_name": "TAS",
        "is_verified": True,
        "tier": "Verified Organizer",
        "region": "North America & Global",
        "founded_year": 2021,
        "logo": "images/orgs/titan.svg",
        "tagline": "Cross-platform Rocket League and EA FC championships every split.",
        "description": (
            "Titan Arena Series hosts structured seasonal championships across console "
            "and PC titles with standardized check-in windows, live bracket tracking, "
            "and seasonal leaderboard points."
        ),
        "website": "https://arenahub.example.com/orgs/titan-arena-series",
        "discord_handle": "titanarena",
        "email": "admins@titanarena.arenahub.test",
        "events_hosted_count": 11,
        "total_prize_distributed": "$19,400",
        "featured_tournaments": ["rocket-league-velocity-clash"],
    },
    {
        "slug": "pulse-community-cups",
        "name": "Pulse Community Cups",
        "short_name": "PCC",
        "is_verified": False,
        "tier": "Community Partner",
        "region": "Global",
        "founded_year": 2024,
        "logo": "images/orgs/pulse.svg",
        "tagline": "Open-entry weekly tournaments designed for emerging rosters.",
        "description": (
            "Pulse Community Cups lowers the barrier to competitive esports with "
            "beginner-friendly brackets, rapid solo check-in, and weekly community "
            "spotlights across Valorant and EA Sports FC 25."
        ),
        "website": "https://arenahub.example.com/orgs/pulse-community-cups",
        "discord_handle": "pulsecups",
        "email": "community@pulsecups.arenahub.test",
        "events_hosted_count": 18,
        "total_prize_distributed": "$9,600",
        "featured_tournaments": ["ea-fc-25-pro-ladder-showdown"],
    },
]

TOURNAMENTS = [
    {
        "slug": "valorant-champions-circuit-winter-split",
        "title": "Valorant Champions Circuit — Winter Split",
        "game_slug": "valorant",
        "game_name": "Valorant",
        "banner_image": "images/banners/valorant-banner.svg",
        "organizer_slug": "apex-esports-circuit",
        "organizer_name": "Apex Esports Circuit",
        "organizer_verified": True,
        "status": "ongoing",
        "registration_status": "closed",
        "is_featured": True,
        "prize_pool": "$5,000",
        "prize_pool_value": 5000,
        "entry_fee": "Free",
        "registered_teams": 16,
        "max_teams": 16,
        "capacity_percent": 100,
        "team_type": "5v5 Squads",
        "format": "Double Elimination",
        "platform": "PC",
        "region": "South Asia & Global",
        "start_date": "Dec 12, 2026",
        "end_date": "Dec 22, 2026",
        "registration_deadline": "Dec 10, 2026 · 18:00 UTC",
        "summary": (
            "Sixteen qualified Valorant squads battle through an upper and lower "
            "bracket in the flagship Winter Split championship."
        ),
        "description": (
            "The Valorant Champions Circuit Winter Split brings together sixteen "
            "high-performing rosters for ten days of structured Best-of-3 series and a "
            "Best-of-5 Grand Final. All matches follow standard competitive tournament "
            "mode settings with vetted referees assigned to every playoff round."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$2,800", "share": "56%"},
            {"place": "2nd Place", "amount": "$1,300", "share": "26%"},
            {"place": "3rd Place", "amount": "$650", "share": "13%"},
            {"place": "Playoff MVP", "amount": "$250", "share": "5%"},
        ],
        "important_dates": [
            {"label": "Registration Opened", "date": "Nov 24, 2026", "detail": "Roster lock required at confirmation"},
            {"label": "Registration Closed", "date": "Dec 10, 2026", "detail": "16/16 slots filled"},
            {"label": "Tournament Kickoff", "date": "Dec 12, 2026", "detail": "Upper Bracket Round 1 (Bo3)"},
            {"label": "Grand Finals", "date": "Dec 22, 2026", "detail": "Best-of-5 Championship Series"},
        ],
        "rules": [
            {
                "title": "Eligibility & Rosters",
                "items": [
                    "Each roster must register exactly 5 starting players and up to 1 substitute.",
                    "All players must have an active Riot account in good standing with no active competitive bans.",
                    "Roster changes are locked once check-in closes prior to Round 1.",
                ],
            },
            {
                "title": "Match Format & Map Veto",
                "items": [
                    "Upper Bracket and Lower Bracket series are Best-of-3 (Bo3); Grand Final is Best-of-5 (Bo5).",
                    "Higher seed chooses Team A/B side selection; map pool follows current active competitive rotation.",
                    "Overtime is set to Win by 2 in competitive tournament mode.",
                ],
            },
            {
                "title": "Fair Play & Punctuality",
                "items": [
                    "Teams have a 15-minute grace period from scheduled match time before a map forfeit.",
                    "All disputes must include match screenshots and be submitted within 15 minutes of match end.",
                ],
            },
        ],
    },
    {
        "slug": "cs2-tactical-masters-open",
        "title": "CS2 Tactical Masters Open",
        "game_slug": "cs2",
        "game_name": "Counter-Strike 2",
        "banner_image": "images/banners/cs2-banner.svg",
        "organizer_slug": "vanguard-gaming-league",
        "organizer_name": "Vanguard Gaming League",
        "organizer_verified": True,
        "status": "upcoming",
        "registration_status": "open",
        "is_featured": True,
        "prize_pool": "$3,500",
        "prize_pool_value": 3500,
        "entry_fee": "Free",
        "registered_teams": 22,
        "max_teams": 32,
        "capacity_percent": 69,
        "team_type": "5v5 Squads",
        "format": "Single Elimination",
        "platform": "PC",
        "region": "Europe & International",
        "start_date": "Dec 27, 2026",
        "end_date": "Dec 30, 2026",
        "registration_deadline": "Dec 25, 2026 · 20:00 UTC",
        "summary": (
            "Open 32-team Counter-Strike 2 showdown featuring MR12 rules, active duty "
            "map vetoes, and single-elimination playoff intensity."
        ),
        "description": (
            "Built for sharp tactical squads looking to close the year on a high note, "
            "CS2 Tactical Masters Open features 32 open slots, transparent seeding, and "
            "verified server check-ins across four competitive days."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$2,000", "share": "57%"},
            {"place": "2nd Place", "amount": "$1,000", "share": "29%"},
            {"place": "3rd–4th Place", "amount": "$250 each", "share": "14%"},
        ],
        "important_dates": [
            {"label": "Registration Open", "date": "Dec 01, 2026", "detail": "Open until 32 teams confirmed"},
            {"label": "Check-in Window", "date": "Dec 27, 2026 · 15:00 UTC", "detail": "Mandatory captain check-in"},
            {"label": "Round of 32 & 16", "date": "Dec 27–28, 2026", "detail": "Best-of-1 early rounds"},
            {"label": "Quarterfinals to Final", "date": "Dec 29–30, 2026", "detail": "Best-of-3 playoffs & Grand Final"},
        ],
        "rules": [
            {
                "title": "Roster & Anti-Cheat",
                "items": [
                    "5 core players plus 1 optional coach/substitute per team.",
                    "VAC-banned or platform-banned accounts are strictly ineligible.",
                ],
            },
            {
                "title": "Competitive Settings",
                "items": [
                    "MR12 competitive ruleset on latest CS2 Premier Active Duty map pool.",
                    "Quarterfinals, Semifinals, and Grand Final are Best-of-3.",
                ],
            },
        ],
    },
    {
        "slug": "dota-2-sovereign-cup",
        "title": "Dota 2 Sovereign Cup",
        "game_slug": "dota-2",
        "game_name": "Dota 2",
        "banner_image": "images/banners/dota-2-banner.svg",
        "organizer_slug": "nova-competitive",
        "organizer_name": "Nova Competitive",
        "organizer_verified": True,
        "status": "upcoming",
        "registration_status": "closing_soon",
        "is_featured": True,
        "prize_pool": "$4,200",
        "prize_pool_value": 4200,
        "entry_fee": "$15 / team",
        "registered_teams": 14,
        "max_teams": 16,
        "capacity_percent": 88,
        "team_type": "5v5 Squads",
        "format": "Group Stage + Playoffs",
        "platform": "PC",
        "region": "Global",
        "start_date": "Dec 20, 2026",
        "end_date": "Dec 23, 2026",
        "registration_deadline": "Dec 18, 2026 · 16:00 UTC",
        "summary": (
            "Final two spots remaining for the sixteen-team Captain's Mode Dota 2 "
            "Sovereign Cup with four balanced round-robin groups."
        ),
        "description": (
            "The Dota 2 Sovereign Cup opens with four groups of four teams in a "
            "Best-of-2 round-robin stage before advancing the top two squads from each "
            "group into an eight-team double-elimination playoff bracket."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$2,200", "share": "52%"},
            {"place": "2nd Place", "amount": "$1,100", "share": "26%"},
            {"place": "3rd Place", "amount": "$600", "share": "14%"},
            {"place": "4th Place", "amount": "$300", "share": "8%"},
        ],
        "important_dates": [
            {"label": "Registration Closes", "date": "Dec 18, 2026", "detail": "Only 2 slots left"},
            {"label": "Group Stage", "date": "Dec 20–21, 2026", "detail": "Bo2 Round-Robin (4 groups)"},
            {"label": "Playoffs", "date": "Dec 22, 2026", "detail": "Double Elimination Bo3"},
            {"label": "Grand Final", "date": "Dec 23, 2026", "detail": "Bo5 Captain's Mode Final"},
        ],
        "rules": [
            {
                "title": "Lobby Rules",
                "items": [
                    "All games are played in Captains Mode on the latest Dota 2 gameplay patch.",
                    "Lobby passwords and side/first-pick coin tosses are posted on each match page.",
                ],
            },
            {
                "title": "Standings & Tiebreakers",
                "items": [
                    "Group standings prioritize series wins, head-to-head result, then match duration.",
                ],
            },
        ],
    },
    {
        "slug": "ea-fc-25-pro-ladder-showdown",
        "title": "EA FC 25 Pro Ladder Showdown",
        "game_slug": "ea-fc-25",
        "game_name": "EA Sports FC 25",
        "banner_image": "images/banners/ea-fc-25-banner.svg",
        "organizer_slug": "pulse-community-cups",
        "organizer_name": "Pulse Community Cups",
        "organizer_verified": False,
        "status": "ongoing",
        "registration_status": "open",
        "is_featured": False,
        "prize_pool": "$1,500",
        "prize_pool_value": 1500,
        "entry_fee": "Free",
        "registered_teams": 46,
        "max_teams": 64,
        "capacity_percent": 72,
        "team_type": "1v1 Solo",
        "format": "Swiss System",
        "platform": "Cross-Platform",
        "region": "Global",
        "start_date": "Dec 14, 2026",
        "end_date": "Dec 19, 2026",
        "registration_deadline": "Dec 17, 2026 · 17:00 UTC",
        "summary": (
            "Cross-platform 1v1 EA Sports FC 25 Swiss rounds leading into a top-16 "
            "televised-style knockout finale."
        ),
        "description": (
            "Compete across six competitive Swiss rounds where every win pairs you "
            "against an opponent with a matching record. Top 16 players qualify for the "
            "knockout finals bracket."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$800", "share": "53%"},
            {"place": "2nd Place", "amount": "$450", "share": "30%"},
            {"place": "3rd Place", "amount": "$250", "share": "17%"},
        ],
        "important_dates": [
            {"label": "Swiss Rounds Live", "date": "Dec 14–18, 2026", "detail": "Late registration open until Round 4"},
            {"label": "Top 16 Cut", "date": "Dec 18, 2026 · 22:00 UTC", "detail": "Top 16 Swiss scores advance"},
            {"label": "Knockout Finals", "date": "Dec 19, 2026", "detail": "Single Elimination Bo3"},
        ],
        "rules": [
            {
                "title": "Match Settings",
                "items": [
                    "6-minute halves, Online Friendlies / Ultimate Team Classic Match mode.",
                    "Cross-play enabled across PS5, Xbox Series X|S, and PC.",
                ],
            },
        ],
    },
    {
        "slug": "rocket-league-velocity-clash",
        "title": "Rocket League Velocity Clash",
        "game_slug": "rocket-league",
        "game_name": "Rocket League",
        "banner_image": "images/banners/rocket-league-banner.svg",
        "organizer_slug": "titan-arena-series",
        "organizer_name": "Titan Arena Series",
        "organizer_verified": True,
        "status": "upcoming",
        "registration_status": "open",
        "is_featured": False,
        "prize_pool": "$2,000",
        "prize_pool_value": 2000,
        "entry_fee": "Free",
        "registered_teams": 11,
        "max_teams": 24,
        "capacity_percent": 46,
        "team_type": "3v3 Squads",
        "format": "Double Elimination",
        "platform": "Cross-Platform",
        "region": "North America & Global",
        "start_date": "Dec 28, 2026",
        "end_date": "Dec 29, 2026",
        "registration_deadline": "Dec 27, 2026 · 19:00 UTC",
        "summary": (
            "Fast-paced 3v3 cross-platform Rocket League double-elimination cup "
            "featuring Best-of-5 sets throughout the bracket."
        ),
        "description": (
            "Velocity Clash delivers crisp two-day bracket play for 24 Rocket League "
            "rosters across PC, PlayStation, Xbox, and Switch with standardized private "
            "match lobbies and quick score reporting."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$1,200", "share": "60%"},
            {"place": "2nd Place", "amount": "$550", "share": "27.5%"},
            {"place": "3rd Place", "amount": "$250", "share": "12.5%"},
        ],
        "important_dates": [
            {"label": "Registration Closes", "date": "Dec 27, 2026", "detail": "24 team cap"},
            {"label": "Upper Bracket Day 1", "date": "Dec 28, 2026", "detail": "Bo5 Upper & Lower Rounds"},
            {"label": "Championship Sunday", "date": "Dec 29, 2026", "detail": "Bo7 Grand Final with bracket reset"},
        ],
        "rules": [
            {
                "title": "Arena & Series Format",
                "items": [
                    "Standard 3v3 Soccar on DFH Stadium; no mutators.",
                    "All series are Best-of-5 except the Grand Final (Best-of-7).",
                ],
            },
        ],
    },
    {
        "slug": "league-of-legends-rift-rivals",
        "title": "League of Legends Rift Rivals",
        "game_slug": "league-of-legends",
        "game_name": "League of Legends",
        "banner_image": "images/banners/league-of-legends-banner.svg",
        "organizer_slug": "ironclad-tournaments",
        "organizer_name": "Ironclad Tournaments",
        "organizer_verified": True,
        "status": "upcoming",
        "registration_status": "open",
        "is_featured": True,
        "prize_pool": "$3,000",
        "prize_pool_value": 3000,
        "entry_fee": "Free",
        "registered_teams": 8,
        "max_teams": 16,
        "capacity_percent": 50,
        "team_type": "5v5 Squads",
        "format": "Swiss + Playoffs",
        "platform": "PC",
        "region": "MENA & Asia",
        "start_date": "Jan 03, 2027",
        "end_date": "Jan 06, 2027",
        "registration_deadline": "Jan 01, 2027 · 18:00 UTC",
        "summary": (
            "Kick off the new season on Summoner's Rift with 16 competitive 5v5 "
            "squads in a Swiss-seeded Fearless Draft playoff."
        ),
        "description": (
            "League of Legends Rift Rivals opens 2027 with structured Swiss seeding "
            "leading into a top-8 single-elimination bracket. Designed for coordinated "
            "5v5 teams seeking organized officiating and predictable match slots."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$1,600", "share": "53%"},
            {"place": "2nd Place", "amount": "$900", "share": "30%"},
            {"place": "3rd Place", "amount": "$500", "share": "17%"},
        ],
        "important_dates": [
            {"label": "Registration Closes", "date": "Jan 01, 2027", "detail": "Roster verification closes 18:00 UTC"},
            {"label": "Swiss Stage", "date": "Jan 03–04, 2027", "detail": "5 rounds Bo1"},
            {"label": "Playoffs & Final", "date": "Jan 05–06, 2027", "detail": "Top 8 Bo3 / Final Bo5"},
        ],
        "rules": [
            {
                "title": "Draft & Punctuality",
                "items": [
                    "Tournament Draft mode on Summoner's Rift, latest live patch.",
                    "10-minute grace period for lobby assembly; 15-minute pause allowance per team.",
                ],
            },
        ],
    },
    {
        "slug": "valorant-ignition-campus-clash",
        "title": "Valorant Ignition: Campus Clash",
        "game_slug": "valorant",
        "game_name": "Valorant",
        "banner_image": "images/banners/valorant-banner.svg",
        "organizer_slug": "pulse-community-cups",
        "organizer_name": "Pulse Community Cups",
        "organizer_verified": False,
        "status": "upcoming",
        "registration_status": "open",
        "is_featured": False,
        "prize_pool": "$1,200",
        "prize_pool_value": 1200,
        "entry_fee": "Free",
        "registered_teams": 9,
        "max_teams": 16,
        "capacity_percent": 56,
        "team_type": "5v5 Squads",
        "format": "Single Elimination",
        "platform": "PC",
        "region": "South Asia & Global",
        "start_date": "Jan 09, 2027",
        "end_date": "Jan 10, 2027",
        "registration_deadline": "Jan 08, 2027 · 16:00 UTC",
        "summary": (
            "An accessible weekend Valorant tournament built for university rosters "
            "and emerging ranked stacks."
        ),
        "description": (
            "Ignition: Campus Clash gives up-and-coming five-stacks structured match "
            "experience over a single weekend with live admin support and guaranteed "
            "three-match placement consolation brackets for early exits."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$700", "share": "58%"},
            {"place": "2nd Place", "amount": "$350", "share": "29%"},
            {"place": "3rd Place", "amount": "$150", "share": "13%"},
        ],
        "important_dates": [
            {"label": "Registration Deadline", "date": "Jan 08, 2027", "detail": "16 squads max"},
            {"label": "Bracket Kickoff", "date": "Jan 09, 2027", "detail": "Bo1 Opening Rounds"},
            {"label": "Semis & Final", "date": "Jan 10, 2027", "detail": "Bo3 Semifinals & Grand Final"},
        ],
        "rules": [
            {
                "title": "Entry & Roster Policy",
                "items": [
                    "Open to all eligible players; at least 3 players should check in 30 minutes early.",
                ],
            },
        ],
    },
    {
        "slug": "cs2-wingman-midnight-cup",
        "title": "CS2 Wingman Midnight Cup",
        "game_slug": "cs2",
        "game_name": "Counter-Strike 2",
        "banner_image": "images/banners/cs2-banner.svg",
        "organizer_slug": "ironclad-tournaments",
        "organizer_name": "Ironclad Tournaments",
        "organizer_verified": True,
        "status": "ongoing",
        "registration_status": "closed",
        "is_featured": False,
        "prize_pool": "$800",
        "prize_pool_value": 800,
        "entry_fee": "Free",
        "registered_teams": 16,
        "max_teams": 16,
        "capacity_percent": 100,
        "team_type": "2v2 Duos",
        "format": "Single Elimination",
        "platform": "PC",
        "region": "MENA & Asia",
        "start_date": "Dec 15, 2026",
        "end_date": "Dec 16, 2026",
        "registration_deadline": "Dec 14, 2026 · 20:00 UTC",
        "summary": (
            "Single-night 2v2 Wingman sprint bracket running across Inferno, Nuke, "
            "and Overpass."
        ),
        "description": (
            "Sixteen duos face off in a rapid evening CS2 Wingman tournament designed "
            "to finish in under four hours with MR8 rules and instant admin match verification."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$500", "share": "62.5%"},
            {"place": "2nd Place", "amount": "$300", "share": "37.5%"},
        ],
        "important_dates": [
            {"label": "Bracket Live", "date": "Dec 15, 2026", "detail": "Round of 16 & Quarterfinals"},
            {"label": "Finals Night", "date": "Dec 16, 2026", "detail": "Bo3 Wingman Final"},
        ],
        "rules": [
            {
                "title": "Wingman Format",
                "items": [
                    "2v2 Wingman MR8 on official Valve Wingman maps.",
                ],
            },
        ],
    },
    {
        "slug": "rocket-league-regional-spotlight",
        "title": "Rocket League Regional Spotlight",
        "game_slug": "rocket-league",
        "game_name": "Rocket League",
        "banner_image": "images/banners/rocket-league-banner.svg",
        "organizer_slug": "apex-esports-circuit",
        "organizer_name": "Apex Esports Circuit",
        "organizer_verified": True,
        "status": "upcoming",
        "registration_status": "open",
        "is_featured": False,
        "prize_pool": "$1,000",
        "prize_pool_value": 1000,
        "entry_fee": "Free",
        "registered_teams": 5,
        "max_teams": 16,
        "capacity_percent": 31,
        "team_type": "3v3 Squads",
        "format": "Round-Robin Groups",
        "platform": "Cross-Platform",
        "region": "South Asia & Global",
        "start_date": "Jan 16, 2027",
        "end_date": "Jan 17, 2027",
        "registration_deadline": "Jan 15, 2027 · 18:00 UTC",
        "summary": (
            "Guaranteed group matches for every roster followed by a top-4 elimination "
            "bracket."
        ),
        "description": (
            "Regional Spotlight maximizes court time for developing 3v3 Rocket League "
            "teams by placing all entrants into balanced groups before crowning the "
            "champion in a Best-of-7 final."
        ),
        "prize_breakdown": [
            {"place": "1st Place", "amount": "$600", "share": "60%"},
            {"place": "2nd Place", "amount": "$275", "share": "27.5%"},
            {"place": "3rd Place", "amount": "$125", "share": "12.5%"},
        ],
        "important_dates": [
            {"label": "Registration Closes", "date": "Jan 15, 2027", "detail": "16 team cap"},
            {"label": "Group Playoffs", "date": "Jan 16–17, 2027", "detail": "Bo5 Groups & Playoffs"},
        ],
        "rules": [
            {
                "title": "Match Procedure",
                "items": [
                    "Private Match lobby name/password created by the higher-seeded captain.",
                ],
            },
        ],
    },
    {
        "slug": "dota-2-autumn-invitational",
        "title": "Dota 2 Autumn Invitational",
        "game_slug": "dota-2",
        "game_name": "Dota 2",
        "banner_image": "images/banners/dota-2-banner.svg",
        "organizer_slug": "vanguard-gaming-league",
        "organizer_name": "Vanguard Gaming League",
        "organizer_verified": True,
        "status": "completed",
        "registration_status": "completed",
        "is_featured": False,
        "prize_pool": "$2,500",
        "prize_pool_value": 2500,
        "entry_fee": "Free",
        "registered_teams": 16,
        "max_teams": 16,
        "capacity_percent": 100,
        "team_type": "5v5 Squads",
        "format": "Double Elimination",
        "platform": "PC",
        "region": "Europe & International",
        "start_date": "Nov 18, 2026",
        "end_date": "Nov 24, 2026",
        "registration_deadline": "Concluded",
        "summary": (
            "Completed sixteen-team Autumn Invitational concluded with a 3–1 Grand "
            "Final victory by Crimson Aegis."
        ),
        "description": (
            "The Autumn Invitational ran cleanly across six days with 29 played series "
            "and verified payouts settled within 48 hours of the Grand Final."
        ),
        "prize_breakdown": [
            {"place": "1st Place — Crimson Aegis", "amount": "$1,500", "share": "60%"},
            {"place": "2nd Place — Northwatch Five", "amount": "$700", "share": "28%"},
            {"place": "3rd Place — Obsidian Core", "amount": "$300", "share": "12%"},
        ],
        "important_dates": [
            {"label": "Started", "date": "Nov 18, 2026", "detail": "16 rosters checked in"},
            {"label": "Concluded", "date": "Nov 24, 2026", "detail": "Grand Final completed"},
        ],
        "rules": [
            {
                "title": "Archived Ruleset",
                "items": [
                    "Standard Valve Captains Mode competitive tournament ruleset.",
                ],
            },
        ],
    },
    {
        "slug": "league-of-legends-midnight-clash",
        "title": "League of Legends Midnight Clash",
        "game_slug": "league-of-legends",
        "game_name": "League of Legends",
        "banner_image": "images/banners/league-of-legends-banner.svg",
        "organizer_slug": "nova-competitive",
        "organizer_name": "Nova Competitive",
        "organizer_verified": True,
        "status": "completed",
        "registration_status": "completed",
        "is_featured": False,
        "prize_pool": "$1,800",
        "prize_pool_value": 1800,
        "entry_fee": "Free",
        "registered_teams": 16,
        "max_teams": 16,
        "capacity_percent": 100,
        "team_type": "5v5 Squads",
        "format": "Single Elimination",
        "platform": "PC",
        "region": "Global",
        "start_date": "Nov 08, 2026",
        "end_date": "Nov 10, 2026",
        "registration_deadline": "Concluded",
        "summary": (
            "Weekend Summoner's Rift sprint tournament completed with Solaris "
            "Esports claiming first place."
        ),
        "description": (
            "Sixteen 5v5 squads competed across a brisk three-day single-elimination "
            "bracket featuring Draft Pick Best-of-3 semifinals and finals."
        ),
        "prize_breakdown": [
            {"place": "1st Place — Solaris Esports", "amount": "$1,100", "share": "61%"},
            {"place": "2nd Place — Riftwalkers", "amount": "$500", "share": "28%"},
            {"place": "3rd Place — Azure Crest", "amount": "$200", "share": "11%"},
        ],
        "important_dates": [
            {"label": "Started", "date": "Nov 08, 2026", "detail": "Opening Round of 16"},
            {"label": "Concluded", "date": "Nov 10, 2026", "detail": "Championship crowned"},
        ],
        "rules": [
            {
                "title": "Archived Ruleset",
                "items": [
                    "Tournament Draft on Summoner's Rift, live competitive patch.",
                ],
            },
        ],
    },
    {
        "slug": "ea-fc-25-weekend-champions-cup",
        "title": "EA FC 25 Weekend Champions Cup",
        "game_slug": "ea-fc-25",
        "game_name": "EA Sports FC 25",
        "banner_image": "images/banners/ea-fc-25-banner.svg",
        "organizer_slug": "titan-arena-series",
        "organizer_name": "Titan Arena Series",
        "organizer_verified": True,
        "status": "completed",
        "registration_status": "completed",
        "is_featured": False,
        "prize_pool": "$1,000",
        "prize_pool_value": 1000,
        "entry_fee": "Free",
        "registered_teams": 32,
        "max_teams": 32,
        "capacity_percent": 100,
        "team_type": "1v1 Solo",
        "format": "Single Elimination",
        "platform": "Cross-Platform",
        "region": "North America & Global",
        "start_date": "Nov 02, 2026",
        "end_date": "Nov 03, 2026",
        "registration_deadline": "Concluded",
        "summary": (
            "Full 32-player cross-platform 1v1 football bracket completed with "
            "undefeated run by KStriker99."
        ),
        "description": (
            "Thirty-two solo competitors completed five straight knockout rounds in "
            "the November Weekend Champions Cup with verified match screenshots."
        ),
        "prize_breakdown": [
            {"place": "1st Place — KStriker99", "amount": "$650", "share": "65%"},
            {"place": "2nd Place — ValdezFC", "amount": "$250", "share": "25%"},
            {"place": "3rd Place — AeroPlayz", "amount": "$100", "share": "10%"},
        ],
        "important_dates": [
            {"label": "Started", "date": "Nov 02, 2026", "detail": "Round of 32 kickoff"},
            {"label": "Concluded", "date": "Nov 03, 2026", "detail": "Final match verified"},
        ],
        "rules": [
            {
                "title": "Archived Ruleset",
                "items": [
                    "Classic 1v1 Online Friendly rules, 6-minute halves.",
                ],
            },
        ],
    },
]


def get_games():
    """Return supported games with resolved static asset URLs."""
    return [
        {
            **game,
            "cover_url": static(game["cover_image"]),
            "banner_url": static(game["banner_image"]),
        }
        for game in GAMES
    ]


def get_game_by_slug(slug: str):
    """Return a single game dictionary matching `slug`, or None."""
    for game in get_games():
        if game["slug"] == slug:
            return game
    return None


def get_organizations():
    """Return organizations enriched with published/active event counts and logo URLs.

    Counts are computed from the raw TOURNAMENTS dataset (not the enriched
    getters) to avoid mutual recursion between get_organizations() and
    get_tournaments().
    """
    published_counts = {}
    active_counts = {}
    for item in TOURNAMENTS:
        org_slug = item["organizer_slug"]
        published_counts[org_slug] = published_counts.get(org_slug, 0) + 1
        if item["status"] in ("upcoming", "ongoing"):
            active_counts[org_slug] = active_counts.get(org_slug, 0) + 1

    enriched = []
    for org in ORGANIZATIONS:
        enriched.append(
            {
                **org,
                "logo_url": static(org["logo"]),
                "published_count": published_counts.get(org["slug"], 0),
                "active_events_count": active_counts.get(org["slug"], 0),
            }
        )
    return enriched


def get_organization_by_slug(slug: str):
    """Return a single organization dictionary matching `slug`, or None."""
    for org in get_organizations():
        if org["slug"] == slug:
            return org
    return None


def get_tournaments():
    """Return all preview tournaments with resolved URLs and organizer logos."""
    games_by_slug = {g["slug"]: g for g in get_games()}
    orgs_by_slug = {o["slug"]: o for o in get_organizations()}
    enriched = []
    for item in TOURNAMENTS:
        game = games_by_slug[item["game_slug"]]
        org = orgs_by_slug[item["organizer_slug"]]
        enriched.append(
            {
                **item,
                "banner_url": static(item["banner_image"]),
                "game": game,
                "organizer": org,
                "organizer_logo_url": org["logo_url"],
                "spots_remaining": max(item["max_teams"] - item["registered_teams"], 0),
            }
        )
    return enriched


def get_tournament_by_slug(slug: str):
    """Return a single tournament dictionary matching `slug`, or None."""
    for tournament in get_tournaments():
        if tournament["slug"] == slug:
            return tournament
    return None


def get_tournaments_for_game(game_slug: str, status: str = ""):
    """Return tournaments for a specific game, optionally filtered by status."""
    items = [t for t in get_tournaments() if t["game_slug"] == game_slug]
    if status in ("upcoming", "ongoing", "completed"):
        items = [t for t in items if t["status"] == status]
    return items


def get_tournaments_for_organizer(org_slug: str, status: str = ""):
    """Return tournaments published by an organization, optionally filtered by status."""
    items = [t for t in get_tournaments() if t["organizer_slug"] == org_slug]
    if status in ("upcoming", "ongoing", "completed"):
        items = [t for t in items if t["status"] == status]
    return items
