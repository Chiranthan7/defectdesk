-- Start fresh, so this file can run again at any time
DROP TABLE IF EXISTS recall_vehicles;
DROP TABLE IF EXISTS recalls;
DROP TABLE IF EXISTS complaints;

-- One row per customer complaint
CREATE TABLE complaints (
    id        bigint   PRIMARY KEY,
    make      text     NOT NULL,
    family    text     NOT NULL,
    model     text     NOT NULL,
    year      smallint NOT NULL,
    received  date     NOT NULL,
    crash     boolean  NOT NULL,
    fire      boolean  NOT NULL,
    injured   smallint NOT NULL,
    deaths    smallint NOT NULL,
    parts     text,
    text      text     NOT NULL
);

-- One row per official recall
CREATE TABLE recalls (
    id            text    PRIMARY KEY,
    report_date   date    NOT NULL,
    affected      integer NOT NULL,
    do_not_drive  boolean NOT NULL,
    park_outside  boolean NOT NULL,
    parts         text    NOT NULL,
    defect        text    NOT NULL,
    risk          text    NOT NULL,
    repair        text    NOT NULL
);

-- One row for every car model and year that a recall covers
CREATE TABLE recall_vehicles (
    recall_id  text     NOT NULL REFERENCES recalls (id),
    make       text     NOT NULL,
    family     text     NOT NULL,
    model      text     NOT NULL,
    year       smallint NOT NULL,
    PRIMARY KEY (recall_id, make, model, year)
);

-- We always search by brand, family and year
CREATE INDEX complaints_car_idx ON complaints (make, family, year);
CREATE INDEX recall_vehicles_car_idx ON recall_vehicles (make, family, year);
