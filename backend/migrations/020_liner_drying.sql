CREATE TABLE lining_drying_runs (
    code text PRIMARY KEY,
    toolbox text NOT NULL REFERENCES volunteer_toolboxes(code),
    tray text NOT NULL REFERENCES lining_trays(code),
    station_ref text NOT NULL UNIQUE,
    wet_start_g numeric(8,2) NOT NULL CHECK(wet_start_g>0),
    started_by text NOT NULL REFERENCES users(username)
);
CREATE TABLE lining_sensor_packets (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run text NOT NULL REFERENCES lining_drying_runs(code),
    sensor_material text NOT NULL CHECK(sensor_material IN ('felt','foam')),
    export_ref text NOT NULL UNIQUE
);
CREATE TABLE lining_signals (
    packet bigint NOT NULL REFERENCES lining_sensor_packets(id),
    ordinal integer NOT NULL CHECK(ordinal>=0),
    surface_signal numeric(7,3) NOT NULL,
    depth_signal numeric(7,3) NOT NULL,
    air_signal numeric(7,3) NOT NULL,
    PRIMARY KEY(packet,ordinal)
);
