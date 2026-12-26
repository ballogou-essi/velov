select * from {{ ref('stg_velov') }} where capacite <= 0
