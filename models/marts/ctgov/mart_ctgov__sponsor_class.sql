WITH sponsor_class_metrics AS (

    SELECT
        sponsor_class,

        COUNT_IF(
            latest_overall_status IN (
                'TERMINATED',
                'WITHDRAWN',
                'SUSPENDED'
            )
        ) AS early_stopped_trials,

        COUNT_IF(
            latest_overall_status IN (
                'COMPLETED',
                'TERMINATED',
                'WITHDRAWN',
                'SUSPENDED'
            )
        ) AS closed_trials

    FROM {{ ref('stg_ctgov__studies') }}

    GROUP BY sponsor_class

)

SELECT
    sponsor_class,
    early_stopped_trials,
    closed_trials,

    ROUND(
        early_stopped_trials / NULLIF(closed_trials, 0),
        4
    ) AS early_stop_rate

FROM sponsor_class_metrics