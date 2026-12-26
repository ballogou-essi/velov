-- Une ligne par station : arrondissement (déduit du numéro) et secteur (par distance).
with stations as (
    select station_id, nom, adresse, latitude, longitude, capacite
    from {{ ref('stg_velov') }}
    qualify row_number() over (partition by station_id order by ts_utc desc) = 1
),

distances as (
    select
        s.station_id,
        c.secteur,
        2 * 6371000 * asin(sqrt(
            pow(sin(radians(c.latitude - s.latitude) / 2), 2)
            + cos(radians(s.latitude)) * cos(radians(c.latitude))
              * pow(sin(radians(c.longitude - s.longitude) / 2), 2)
        )) as distance_m,
        c.rayon_m
    from stations s
    cross join {{ ref('secteurs') }} c
),

plus_proche as (
    select station_id, secteur
    from distances
    where distance_m <= rayon_m
    qualify row_number() over (partition by station_id order by distance_m) = 1
)

select
    s.*,
    case
        when s.station_id between 1000 and 9999 then s.station_id // 1000
        when s.station_id between 10000 and 10999 then 10
        else 0
    end as arrondissement_code,
    case
        when s.station_id between 1000 and 9999 then 'Lyon ' || (s.station_id // 1000)
        when s.station_id between 10000 and 10999 then 'Villeurbanne'
        else 'Autre commune'
    end as arrondissement,
    coalesce(
        p.secteur,
        case when s.station_id between 10000 and 10999 then 'Villeurbanne' else 'Autre' end
    ) as secteur
from stations s
left join plus_proche p using (station_id)
