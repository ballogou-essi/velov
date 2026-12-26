-- Taux de remplissage, variation sur 30 minutes et classification, sur tout l'historique.
with s as (
    select * from {{ ref('stg_velov') }}
),

avec_passe as (
    -- dernière observation d'au moins 25 min avant (GitHub Actions n'est pas ponctuel)
    select s.*, p.velos as velos_avant, p.ts_utc as ts_avant
    from s
    asof left join s as p
        on s.station_id = p.station_id
       and s.ts_utc - interval 25 minute >= p.ts_utc
)

select
    a.station_id,
    a.ts_utc,
    a.ts_lyon,
    a.capacite,
    a.velos,
    a.velos_mecaniques,
    a.velos_electriques,
    a.places,
    a.velos / a.capacite                             as taux_velos,
    a.places / a.capacite                            as taux_places,
    case when a.ts_utc - a.ts_avant <= interval 50 minute
         then (a.velos - a.velos_avant) / a.capacite
    end                                              as variation_30min,
    case
        when a.velos = 0 then 'VIDE'
        when a.places = 0 then 'SATUREE'
        when a.velos / a.capacite < 0.20 then 'TENSION_BASSE'
        else 'NORMAL'
    end                                              as etat
from avec_passe a
