-- Question 3, by filing year: how many points partial answers add to the on-time rate, by CAR's
-- label and by the legal term. The simple difference compares the rate with the same rate
-- without them, and two mixes distort it: most answers were partial until 2011, when CAR was
-- late more often than it has been since, and some offices give more of them than others. The
-- "same office" columns compare each answer with the others of its regional office and year.
with offices as (
    select
        extract(year from filed_on) as filed_year,
        regional_office,
        count(*) as complaints,
        countif(answer_type = 'Parcial') as partial_answers,
        countif(is_on_time_per_car) as on_time,
        countif(is_on_time_per_car and answer_type != 'Parcial') as on_time_not_partial,
        countif(answered_within_legal_term) as legal,
        countif(answered_within_legal_term and answer_type != 'Parcial') as legal_not_partial
    from {{ ref("fct_complaints") }}
    -- Answers dated before the filing date are recording errors and cannot be judged.
    where not is_answered_before_filing
    group by filed_year, regional_office
),

-- "Expected" counts the answers that would be on time if the partial ones did as well as the
-- others of their office and year. An office with only partial answers in a year has nothing to
-- compare them with, so it expects what it got.
filed as (
    select
        filed_year,
        sum(complaints) as complaints,
        sum(partial_answers) as partial_answers,
        sum(on_time) as on_time,
        sum(on_time_not_partial) as on_time_not_partial,
        sum(coalesce(
            complaints * safe_divide(on_time_not_partial, complaints - partial_answers), on_time
        )) as on_time_expected,
        sum(legal) as legal,
        sum(legal_not_partial) as legal_not_partial,
        sum(coalesce(
            complaints * safe_divide(legal_not_partial, complaints - partial_answers), legal
        )) as legal_expected
    from offices
    group by rollup (filed_year)
),

rates as (
    select
        filed_year,
        complaints,
        100 * partial_answers / complaints as pct_partial,
        100 * safe_divide(on_time - on_time_not_partial, partial_answers) as pct_partial_on_time,
        100 * on_time / complaints as pct_on_time,
        100 * safe_divide(on_time_not_partial, complaints - partial_answers)
            as pct_on_time_not_partial,
        100 * on_time_expected / complaints as pct_on_time_expected,
        100 * legal / complaints as pct_legal,
        100 * safe_divide(legal_not_partial, complaints - partial_answers)
            as pct_legal_not_partial,
        100 * legal_expected / complaints as pct_legal_expected
    from filed
)

select
    coalesce(cast(filed_year as string), 'all years') as filed,
    complaints,
    round(pct_partial, 1) as pct_partial,
    round(pct_partial_on_time, 1) as pct_partial_on_time_per_car,
    round(pct_on_time, 1) as pct_on_time_per_car,
    round(pct_on_time_not_partial, 1) as pct_on_time_per_car_without_partial,
    round(pct_on_time - pct_on_time_not_partial, 1) as points_added_to_label,
    round(pct_on_time - pct_on_time_expected, 1) as points_added_to_label_same_office,
    round(pct_legal, 1) as pct_within_legal_term,
    round(pct_legal_not_partial, 1) as pct_within_legal_term_without_partial,
    round(pct_legal - pct_legal_not_partial, 1) as points_added_to_legal_term,
    round(pct_legal - pct_legal_expected, 1) as points_added_to_legal_term_same_office
from rates
order by filed
