import json
from django.shortcuts import render, get_object_or_404
from django.core.serializers import serialize
from .models import Team, TeamStat, Player

GENDER_MAP = {"mens": "MALE", "womens": "FEMALE"}
COMPETITION_MAP = {"mens": 41097, "womens": 41098}


def model_to_dict(instance):
    return {
        f.name: getattr(instance, f.name)
        for f in instance._meta.get_fields()
        if hasattr(f, "column")
    }


DIVISIONS = [
    (1, "Division I"),
    (2, "Division II"),
    (3, "Division III"),
]

GENDERS = [
    ("mens", "Men's"),
    ("womens", "Women's"),
]


def index(request):
    return render(
        request,
        "basketball_stats/index.html",
        {"divisions": DIVISIONS, "genders": GENDERS},
    )


def teams_list(request, division_id, gender):
    comp_id = COMPETITION_MAP[gender]
    teams = Team.objects.filter(
        division_id=division_id,
        gender=GENDER_MAP[gender],
        competition_id=comp_id,
    )
    # Build a map of team_id -> {offense: stat, defense: stat}
    stats_qs = TeamStat.objects.filter(
        competition_id=comp_id,
        scope="season",
        division_id=division_id,
    )
    stats_map = {}
    for s in stats_qs:
        entry = stats_map.setdefault(s.team_id, {})
        if s.is_offense:
            entry["off"] = s
        else:
            entry["def"] = s

    # Combine team info with stats
    team_rows = []
    for t in teams:
        stat = stats_map.get(t.team_id, {})
        off = stat.get("off")
        dfn = stat.get("def")
        team_rows.append({
            "team": t,
            "record": f"{off.overall_wins}-{off.overall_losses}" if off else "—",
            "ppg": off.pts_scored_pg if off else None,
            "opp_ppg": off.pts_agst / off.gp if off and off.gp else None,
            "fg_pct": off.fg_pct if off else None,
            "fg3_pct": off.fg3_pct if off else None,
            "ft_pct": off.ft_pct if off else None,
            "rpg": off.reb_pg if off else None,
            "apg": off.ast_pg if off else None,
            "spg": off.stl_pg if off else None,
            "tov_pg": off.tov_pg if off else None,
            "ortg": off.ortg_adj if off else None,
            "drtg": off.drtg_adj if off else None,
            "net_rtg": off.net_rtg_adj if off else None,
            "pace": off.pace if off else None,
        })

    teams_json = json.dumps(
        [
            {
                "pk": r["team"].pk,
                **{
                    f.name: getattr(r["team"], f.name)
                    for f in r["team"]._meta.get_fields()
                    if hasattr(f, "column")
                },
            }
            for r in team_rows
        ]
    )
    return render(
        request,
        "basketball_stats/teams_list.html",
        {
            "team_rows": team_rows,
            "teams_json": teams_json,
            "division": division_id,
            "gender": GENDER_MAP[gender],
            "gender_slug": gender,
        },
    )


def conferences_list(request, division_id, gender, conference_id=None):
    teams = Team.objects.filter(
        division_id=division_id,
        gender=GENDER_MAP[gender],
        competition_id=COMPETITION_MAP[gender],
    )
    if conference_id is not None:
        teams = teams.filter(conference_id=conference_id)
    seen = set()
    unique_teams = []
    for t in teams:
        key = t.team_id
        if key not in seen:
            seen.add(key)
            unique_teams.append(t)
    conferences = {}
    for t in unique_teams:
        conf = t.conference_short_name or "Independent"
        conferences.setdefault(conf, []).append(t)
    for conf in conferences:
        conferences[conf].sort(key=lambda t: (t.team_market, t.team_name))
    conferences = dict(sorted(conferences.items()))
    return render(
        request,
        "basketball_stats/conferences_list.html",
        {
            "conferences": conferences,
            "division": division_id,
            "gender": GENDER_MAP[gender],
            "gender_slug": gender,
        },
    )


def players_list(request, division_id, gender):
    comp_id = COMPETITION_MAP[gender]
    gender_db = GENDER_MAP[gender]
    players = Player.objects.filter(
        gender=gender_db,
        competition_id=comp_id,
        scope="season",
        division_id=division_id,
    ).select_related()

    # Build team color map
    teams = Team.objects.filter(
        division_id=division_id,
        gender=gender_db,
        competition_id=comp_id,
    )
    team_color_map = {}
    for t in teams:
        team_color_map[t.team_id] = {
            "hex_color1": t.hex_color1,
            "hex_color2": t.hex_color2,
        }

    player_rows = []
    for p in players:
        colors = team_color_map.get(p.team_id, {})
        player_rows.append({
            "player": p,
            "team_display": f"{p.team_market} {p.team_name}",
            "hex_color1": colors.get("hex_color1", ""),
            "hex_color2": colors.get("hex_color2", ""),
        })

    return render(
        request,
        "basketball_stats/players_list.html",
        {
            "player_rows": player_rows,
            "division": division_id,
            "gender": gender_db,
            "gender_slug": gender,
        },
    )


def team_detail(request, division_id, gender, team_id):
    comp_id = COMPETITION_MAP[gender]
    team = Team.objects.filter(
        team_id=team_id, division_id=division_id, gender=GENDER_MAP[gender], competition_id=comp_id
    ).first()
    team_stats = TeamStat.objects.filter(team_id=team_id, competition_id=comp_id)
    players = Player.objects.filter(
        team_id=team_id, gender=GENDER_MAP[gender], scope="season", competition_id=comp_id
    )

    def safe_serialize(obj):
        from datetime import datetime

        if isinstance(obj, datetime):
            return obj.isoformat()
        return obj

    players_json = json.dumps(
        [model_to_dict(p) for p in players], default=safe_serialize
    )
    team_stats_json = json.dumps(
        [model_to_dict(s) for s in team_stats], default=safe_serialize
    )
    return render(
        request,
        "basketball_stats/team_detail.html",
        {
            "team": team,
            "players": players,
            "players_json": players_json,
            "team_stats_json": team_stats_json,
            "division": division_id,
            "gender": GENDER_MAP[gender],
            "gender_slug": gender,
        },
    )
