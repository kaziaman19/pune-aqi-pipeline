{#
  CPCB sub-index for a 24-hour mean, by straight-line interpolation between the published
  breakpoints. Values above the top breakpoint are capped at 500.
#}
{% macro aqi_sub_index(value, pollutant) %}
{%- set breakpoints = {
    'pm25': [(0, 30, 0, 50), (30, 60, 50, 100), (60, 90, 100, 200),
             (90, 120, 200, 300), (120, 250, 300, 400), (250, 380, 400, 500)],
    'pm10': [(0, 50, 0, 50), (50, 100, 50, 100), (100, 250, 100, 200),
             (250, 350, 200, 300), (350, 430, 300, 400), (430, 510, 400, 500)],
}[pollutant] -%}
case
    when {{ value }} is null then null
    {%- for c_lo, c_hi, i_lo, i_hi in breakpoints %}
    when {{ value }} <= {{ c_hi }}
        then {{ i_lo }} + ({{ value }} - {{ c_lo }}) * {{ i_hi - i_lo }} / {{ c_hi - c_lo }}.0
    {%- endfor %}
    else 500
end
{% endmacro %}
