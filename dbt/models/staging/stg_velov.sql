-- Types, heure de Lyon, déduplication et exclusion des stations fantômes.
with brut as (
    select *
    from read_parquet('{{ var("chemin_brut") }}', union_by_name = true)
),

recent as (
    select *
    from brut
    where collecte_utc >= (select max(collecte_utc) from brut)
                          - to_days({{ var("jours_historique") }})
)

select
    cast(station_id as integer)                      as station_id,
    nom,
    adresse,
    latitude,
    longitude,
    cast(capacite as integer)                        as capacite,
    cast(velos as integer)                           as velos,
    cast(velos_mecaniques as integer)                as velos_mecaniques,
    cast(velos_electriques as integer)               as velos_electriques,
    cast(places as integer)                          as places,
    timezone('UTC', collecte_utc)                    as ts_utc,
    timezone('Europe/Paris', collecte_utc)           as ts_lyon
from recent
where installee and en_location and en_retour
  and capacite > 0
  -- une station muette depuis plus de 24 h renvoie des chiffres périmés
  and remontee_utc >= collecte_utc - interval 24 hour
qualify row_number() over (
    partition by station_id, date_trunc('minute', collecte_utc)
    order by collecte_utc desc
) = 1
