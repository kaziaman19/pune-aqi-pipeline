select city, state, latitude, longitude, study_role
from {{ ref('cities') }}
