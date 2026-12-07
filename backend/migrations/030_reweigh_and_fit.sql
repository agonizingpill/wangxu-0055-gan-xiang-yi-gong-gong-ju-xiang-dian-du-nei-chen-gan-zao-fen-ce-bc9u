CREATE TABLE tray_reweighs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run text NOT NULL REFERENCES lining_drying_runs(code),
    packet bigint NOT NULL REFERENCES lining_sensor_packets(id),
    slip_ref text NOT NULL UNIQUE,
    balance_ref text NOT NULL,
    gross_first_g numeric(8,2) NOT NULL CHECK(gross_first_g>0),
    gross_second_g numeric(8,2) NOT NULL CHECK(gross_second_g>0),
    result text NOT NULL CHECK(result IN ('accepted','repeat')),
    weighed_by text NOT NULL REFERENCES users(username)
);
CREATE TABLE toolbox_refits (
    run text PRIMARY KEY REFERENCES lining_drying_runs(code),
    tray text NOT NULL UNIQUE REFERENCES lining_trays(code),
    reweigh bigint NOT NULL REFERENCES tray_reweighs(id),
    drying_job bigint NOT NULL REFERENCES jobs(id),
    latch_ref text NOT NULL UNIQUE,
    issued_by text NOT NULL REFERENCES users(username)
);
