{# Sample ratio statistic: sum over arms of (observed - expected)^2 / expected, with an equal split expected. #}
{% macro srm_chi2(n) %}
    sum({{ n }} * {{ n }}) * count(*)::double / sum({{ n }}) - sum({{ n }})
{% endmacro %}

{# z for the difference between two click rates, pooled standard error. #}
{% macro two_rate_z(k1, n1, k2, n2) %}
    ({{ k1 }}::double / {{ n1 }} - {{ k2 }}::double / {{ n2 }})
    / nullif(sqrt(
        (({{ k1 }} + {{ k2 }})::double / ({{ n1 }} + {{ n2 }}))
        * (1 - ({{ k1 }} + {{ k2 }})::double / ({{ n1 }} + {{ n2 }}))
        * (1.0 / {{ n1 }} + 1.0 / {{ n2 }})
    ), 0)
{% endmacro %}

{# Repeatable standard normal draw (Box-Muller). The same key always gives the same number, on any number of threads. #}
{% macro normal_draw(key) %}
    sqrt(-2 * ln((md5_number_lower({{ key }} || '|u')::double + 1) / 18446744073709551617.0))
    * cos(2 * pi() * md5_number_lower({{ key }} || '|v')::double / 18446744073709551616.0)
{% endmacro %}

{# Log-likelihood of f failures in n tests at the observed rate. #}
{% macro bernoulli_ll(f, n) %}
    (case when {{ f }} <= 0 or {{ f }} >= {{ n }} then 0
     else {{ f }} * ln({{ f }} / {{ n }}) + ({{ n }} - {{ f }}) * ln(1 - {{ f }} / {{ n }}) end)
{% endmacro %}
