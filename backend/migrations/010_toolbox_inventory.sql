CREATE TABLE volunteer_toolboxes (
    code text PRIMARY KEY,
    station text NOT NULL,
    lining_material text NOT NULL CHECK(lining_material IN ('felt','foam')),
    tray_width_mm integer NOT NULL CHECK(tray_width_mm BETWEEN 50 AND 500)
);
CREATE TABLE lining_trays (
    code text PRIMARY KEY,
    material text NOT NULL CHECK(material IN ('felt','foam')),
    inner_width_mm integer NOT NULL CHECK(inner_width_mm BETWEEN 50 AND 500),
    dry_tare_g numeric(7,2) NOT NULL CHECK(dry_tare_g>0),
    storage_ref text NOT NULL UNIQUE
);
CREATE TABLE drying_reference_runs (
    code text PRIMARY KEY,
    material text NOT NULL CHECK(material IN ('felt','foam')),
    export_ref text NOT NULL UNIQUE
);
CREATE TABLE drying_reference_signals (
    run text NOT NULL REFERENCES drying_reference_runs(code),
    ordinal integer NOT NULL CHECK(ordinal >= 0),
    surface_signal numeric(7,3) NOT NULL,
    depth_signal numeric(7,3) NOT NULL,
    air_signal numeric(7,3) NOT NULL,
    surface_reference_g numeric(7,3) NOT NULL CHECK(surface_reference_g>=0),
    core_reference_g numeric(7,3) NOT NULL CHECK(core_reference_g>=0),
    ambient_reference numeric(7,3) NOT NULL,
    PRIMARY KEY(run,ordinal)
);
