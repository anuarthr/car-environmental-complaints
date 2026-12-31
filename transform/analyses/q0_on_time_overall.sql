-- The headline: how the on-time rate changes with what counts as on time, over every year.
-- CAR's label compares the answer with the deadline CAR recorded for that complaint. The legal
-- term is the general one, 15 business days or 30 under the pandemic decree. The double term
-- grants every extension the law allowed, since the data does not record which ones were given,
-- so the real figure lies between the last two. Answers dated before the filing date are
-- recording errors and are left out.
select
    date(max(released_at)) as released_on,
    count(*) as complaints,
    round(100 * countif(is_on_time_per_car) / count(*), 1) as pct_on_time_per_car,
    round(100 * countif(answered_within_legal_term) / count(*), 1) as pct_within_legal_term,
    round(100 * countif(answered_within_double_term) / count(*), 1) as pct_within_double_term
from {{ ref("fct_complaints") }}
where not is_answered_before_filing
