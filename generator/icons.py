"""Small inline SVG weather icons, keyed by NWS icon slug (e.g. 'bkn', 'snow', 'fzra')."""
_CLOUD_D = "M7.5 18.5h9.2a3.8 3.8 0 0 0 .6-7.55 5.3 5.3 0 0 0-10.2-1.2A3.9 3.9 0 0 0 7.5 18.5z"
CLOUD = f'<path d="{_CLOUD_D}" fill="#c9d6e2"/>'
CLOUD_D = f'<path d="{_CLOUD_D}" fill="#8fa3b5"/>'
SUN = ('<g stroke="#ffb000" stroke-width="1.7" stroke-linecap="round"><path d="M12 1.8v2.2M12 20v2.2M1.8 12h2.2M20 12h2.2M4.8 4.8l1.6 1.6M17.6 17.6l1.6 1.6M4.8 19.2l1.6-1.6M17.6 6.4l1.6-1.6"/></g>'
       '<circle cx="12" cy="12" r="4.3" fill="#ffb000"/>')
MOON = '<path d="M20.2 14.8A8.3 8.3 0 0 1 9.2 3.8a8.3 8.3 0 1 0 11 11z" fill="#dbe7ff"/>'
def _sun_behind(night):
    if night:
        return '<path d="M19.2 8.6A4.6 4.6 0 0 1 13 2.4a4.6 4.6 0 1 0 6.2 6.2z" fill="#dbe7ff"/>'
    return ('<g stroke="#ffb000" stroke-width="1.5" stroke-linecap="round"><path d="M16 1.2v1.8M16 11.4v1.2M9.8 7h1.6M20.6 7h1.8M11.9 2.9l1.2 1.2M18.9 9.9l1.2 1.2M11.9 11.1l1.2-1.2M18.9 4.1l1.2-1.2"/></g>'
            '<circle cx="16" cy="7" r="3.4" fill="#ffb000"/>')
SNOW = ('<g fill="#bfeeff"><circle cx="8" cy="21" r="1"/><circle cx="12" cy="22" r="1"/><circle cx="16" cy="21" r="1"/></g>')
RAIN = '<g stroke="#4fb3ff" stroke-width="1.8" stroke-linecap="round"><path d="M8.6 19.8l-.9 2.3M12.4 19.8l-.9 2.3M16.2 19.8l-.9 2.3"/></g>'
SLEET = '<g stroke="#4fb3ff" stroke-width="1.8" stroke-linecap="round"><path d="M8.6 19.8l-.9 2.3M16.2 19.8l-.9 2.3"/></g><circle cx="12" cy="21.2" r="1" fill="#bfeeff"/>'
FOG = '<g stroke="#b8c6d1" stroke-width="1.8" stroke-linecap="round"><path d="M4 9.5h16M6.5 13.5h11M4 17.5h16"/></g>'
WIND = '<g stroke="#c9d6e2" stroke-width="1.8" stroke-linecap="round" fill="none"><path d="M3 9h11a2.5 2.5 0 1 0-2.5-2.5M3 13h15a2.5 2.5 0 1 1-2.5 2.5M3 17h7"/></g>'
STORM = '<path d="M12.6 17.8 10.2 21.4h2.3l-1 2.4 3.6-4.4h-2.3l1.1-1.6z" fill="#ffd166"/>'

def svg(slug, night=None, cls="wx"):
    slug = (slug or "").split("?")[0]
    parts = [p.split(",")[0] for p in slug.split("/") if p]
    if night is None:
        night = "night" in slug
    cond = parts[-1] if parts and parts[-1] not in ("day", "night") else ""
    body = ""
    if cond in ("skc", "few", "hot", "cold"):
        body = MOON if night else SUN
    elif cond in ("sct", "bkn"):
        body = _sun_behind(night) + CLOUD
    elif cond in ("ovc",):
        body = CLOUD_D
    elif cond in ("snow", "blizzard"):
        body = CLOUD + SNOW
    elif cond in ("rain_snow", "rain_sleet", "snow_sleet", "sleet", "fzra", "rain_fzra", "snow_fzra"):
        body = CLOUD + SLEET
    elif cond in ("rain", "rain_showers", "hi_shwrs", "tsra", "tsra_sct", "tsra_hi"):
        body = CLOUD + RAIN + (STORM if "tsra" in cond else "")
    elif cond in ("fog", "haze", "smoke", "dust"):
        body = FOG
    elif cond in ("wind_skc", "wind_few"):
        body = MOON if night else SUN
    elif cond in ("wind_sct", "wind_bkn", "wind_ovc"):
        body = CLOUD + WIND
    else:
        body = CLOUD
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{body}</svg>'
