-- Variables explicatives + cibles : la station passe-t-elle sous 10 % dans l'heure qui suit ?
with fenetre as (
    select
        *,
        min(taux_velos)  over h as min_velos_1h,
        min(taux_places) over h as min_places_1h,
        max(ts_utc)      over h as fin_observee
    from {{ ref('mart_stations_tension') }}
    window h as (
        partition by station_id order by ts_utc
        range between interval 1 second following and interval 65 minute following
    )
)

select
    f.station_id,
    f.ts_utc,
    f.ts_lyon,
    f.velos,
    f.places,
    f.capacite,
    f.velos_electriques,
    f.taux_velos,
    f.taux_places,
    f.variation_30min,
    hour(f.ts_lyon) * 60 + minute(f.ts_lyon)         as minute_du_jour,
    isodow(f.ts_lyon)                                as jour_semaine,
    d.arrondissement_code,
    -- cible inconnue (NULL) tant que l'heure suivante n'est pas assez couverte
    case when f.fin_observee >= f.ts_utc + interval 45 minute
         then cast(f.min_velos_1h < 0.10 as integer) end  as cible_penurie,
    case when f.fin_observee >= f.ts_utc + interval 45 minute
         then cast(f.min_places_1h < 0.10 as integer) end as cible_saturation
from fenetre f
join {{ ref('dim_stations') }} d using (station_id)
