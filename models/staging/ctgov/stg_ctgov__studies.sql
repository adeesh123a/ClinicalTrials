WITH latest_studies AS (

    SELECT
        NCT_ID,
        RAW_JSON,
        INGESTED_AT

    FROM {{ source('ctgov', 'raw_ctgov__studies') }}

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY NCT_ID
        ORDER BY INGESTED_AT DESC
    ) = 1

)

SELECT

    NCT_ID AS nct_id,

    RAW_JSON:protocolSection:statusModule:overallStatus::VARCHAR
        AS latest_overall_status,

    RAW_JSON:protocolSection:sponsorCollaboratorsModule:
        leadSponsor:class::VARCHAR
        AS sponsor_class,

    RAW_JSON:protocolSection:sponsorCollaboratorsModule:
        leadSponsor:name::VARCHAR
        AS sponsor_name,

    RAW_JSON:protocolSection:designModule:phases[0]::VARCHAR
        AS phase,

    RAW_JSON:protocolSection:statusModule:
        studyFirstSubmitDateStruct:date::DATE
        AS first_submitted_date,

    INGESTED_AT AS ingested_at

FROM latest_studies