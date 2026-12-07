CREATE TABLE furnace_batches (
    code text PRIMARY KEY,
    material text NOT NULL CHECK(material IN ('felt','foam')),
    station_ref text NOT NULL UNIQUE,
    opened_by text NOT NULL REFERENCES users(username),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE furnace_boxes (
    batch text NOT NULL REFERENCES furnace_batches(code),
    box text NOT NULL REFERENCES lining_trays(code),
    tare_g numeric(8,2) NOT NULL CHECK(tare_g>0),
    gross_in_g numeric(8,2) NOT NULL CHECK(gross_in_g>0),
    gross_out_g numeric(8,2) NOT NULL CHECK(gross_out_g>0),
    PRIMARY KEY(batch, box),
    CHECK (gross_in_g > gross_out_g),
    CHECK (gross_out_g >= tare_g)
);
CREATE TABLE furnace_curves (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch text NOT NULL REFERENCES furnace_batches(code),
    export_ref text NOT NULL UNIQUE,
    sensor_material text NOT NULL CHECK(sensor_material IN ('felt','foam')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE furnace_curve_signals (
    curve bigint NOT NULL REFERENCES furnace_curves(id),
    ordinal integer NOT NULL CHECK(ordinal>=0),
    surface_signal numeric(7,3) NOT NULL,
    depth_signal numeric(7,3) NOT NULL,
    air_signal numeric(7,3) NOT NULL,
    PRIMARY KEY(curve, ordinal)
);
CREATE TABLE furnace_curve_estimates (
    curve bigint PRIMARY KEY REFERENCES furnace_curves(id),
    head_total_g numeric(8,3) NOT NULL CHECK(head_total_g>=0),
    tail_total_g numeric(8,3) NOT NULL CHECK(tail_total_g>=0),
    tail_peak_total_g numeric(8,3) NOT NULL CHECK(tail_peak_total_g>=0),
    removed_total_g numeric(8,3) NOT NULL,
    method text NOT NULL,
    reference_sha256 text NOT NULL
);
CREATE TABLE furnace_pairings (
    batch text NOT NULL REFERENCES furnace_batches(code),
    curve bigint NOT NULL REFERENCES furnace_curves(id),
    recommended_box text,
    blank_reason text,
    distance_g numeric(8,3),
    computed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(batch, curve),
    CHECK ((recommended_box IS NULL) <> (blank_reason IS NULL)),
    FOREIGN KEY (batch, recommended_box) REFERENCES furnace_boxes(batch, box)
);
CREATE TABLE furnace_claims (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch text NOT NULL REFERENCES furnace_batches(code),
    curve bigint NOT NULL REFERENCES furnace_curves(id),
    box text NOT NULL,
    decision text NOT NULL CHECK(decision IN ('dry','hold')),
    tail_total_g numeric(8,3) NOT NULL CHECK(tail_total_g>=0),
    box_final_water_g numeric(8,3) NOT NULL CHECK(box_final_water_g>=0),
    recommended_box text,
    distance_g numeric(8,3),
    claimed_by text NOT NULL REFERENCES users(username),
    claimed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(batch, curve),
    UNIQUE(batch, box),
    FOREIGN KEY (batch, box) REFERENCES furnace_boxes(batch, box)
);
