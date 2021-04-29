
CREATE ROLE backend_dba;
ALTER ROLE backend_dba WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS ;
CREATE ROLE keiko;
ALTER ROLE keiko WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS ;
CREATE ROLE keiko_2;
ALTER ROLE keiko_2 WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS ;
CREATE ROLE keiko_rw;
ALTER ROLE keiko_rw WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB NOLOGIN NOREPLICATION NOBYPASSRLS;
CREATE ROLE zeiko;
ALTER ROLE zeiko WITH NOSUPERUSER INHERIT NOCREATEROLE NOCREATEDB LOGIN NOREPLICATION NOBYPASSRLS ;
CREATE SCHEMA export_data;


ALTER SCHEMA export_data OWNER TO postgres;

--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner:
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';
--
-- Name: type_of_ident; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.type_of_ident AS ENUM (
    'bsn',
    'zorgnummer',
    'no-opt-in',
    'bescas',
    'dossier_vaccination'
);


ALTER TYPE public.type_of_ident OWNER TO postgres;

--
-- Name: type_of_status; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.type_of_status AS ENUM (
    'new',
    'screened',
    'approved',
    'denied',
    'revoked',
    'screening_in_process'
);


ALTER TYPE public.type_of_status OWNER TO postgres;--
-- Name: f_age_label(integer); Type: FUNCTION; Schema: public; Owner: backend_dba
--

CREATE FUNCTION public.f_age_label(p_year_of_birth integer) RETURNS character varying
    LANGUAGE plpgsql IMMUTABLE
    AS $$
declare
--- Datum : 17-01-2021
--- Waarom : Keiko versnellen
--- Wie : Jan
--- Meekijken : M. Sijmons
  lc_age_label varchar(16);
begin
 select case
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 10 then '100+'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 9 then '90-99'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 8 then '80-89'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 7 then '70-79'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 6 then '60-69'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 5 then '50-59'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 4 then '40-49'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 3 then '30-39'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 2 then '20-29'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 1 then '10-19'
    when floor((date_part('year', current_date) - p_year_of_birth)/10)+1 > 0 then '0-9'
    end  into lc_age_label;

  return  lc_age_label;
end;
$$;


ALTER FUNCTION public.f_age_label(p_year_of_birth integer) OWNER TO backend_dba;--
-- Name: vaccinations; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.vaccinations (
    id bigint NOT NULL,
    external_id uuid NOT NULL,
    lot_number character varying(255) NOT NULL,
    vaccine_name character varying(255) NOT NULL,
    applicator character varying(255) NOT NULL,
    agb_code character varying(255) NOT NULL,
    selection_criterion smallint,
    year_of_birth smallint,
    postal_code_digits smallint,
    first_vaccination date,
    second_vaccination date,
    gender character varying(255),
    vaccination_location_postal_code_digits smallint NOT NULL,
    payload json NOT NULL,
    orig_message json NOT NULL,
    created_at timestamp(0) without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp(0) without time zone,
    city character varying(126),
    region character varying(126),
    digest character(64),
    type_of_identification public.type_of_ident,
    CONSTRAINT vaccinations_gender_check CHECK (((gender)::text = ANY (ARRAY[('m'::character varying)::text, ('v'::character varying)::text, ('o'::character varying)::text])))
);


ALTER TABLE public.vaccinations OWNER TO backend_dba;
--
-- Name: account_requests; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.account_requests (
    id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    external_id uuid NOT NULL,
    request_data json NOT NULL,
    response_data json,
    created_at timestamp(0) without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp(0) without time zone,
    administrator_id bigint,
    status public.type_of_status DEFAULT 'new'::public.type_of_status NOT NULL
);


ALTER TABLE public.account_requests OWNER TO backend_dba;

--
-- Name: administrators; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.administrators (
    id bigint NOT NULL,
    name character varying(255) NOT NULL,
    email character varying(255) NOT NULL,
    initial_password json,
    otp_url json,
    user_id bigint NOT NULL,
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone,
    phone character varying(255),
    location character varying(255) NOT NULL,
    street_address character varying(512) NOT NULL,
    zipcode character varying(36) NOT NULL,
    city character varying(255) NOT NULL,
    country character varying(126) NOT NULL
);


ALTER TABLE public.administrators OWNER TO backend_dba;

--
-- Name: administrators_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.administrators_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.administrators_id_seq OWNER TO backend_dba;

--
-- Name: administrators_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.administrators_id_seq OWNED BY public.administrators.id;
--
-- Name: bsn_big; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.bsn_big (
    bsn bigint,
    big bigint
);


ALTER TABLE public.bsn_big OWNER TO backend_dba;--
-- Name: bsn_big_encrypted; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.bsn_big_encrypted (
    id bigint NOT NULL,
    bsn character varying(128) NOT NULL,
    big character varying(128) NOT NULL,
    key_id character varying(64) NOT NULL
);


ALTER TABLE public.bsn_big_encrypted OWNER TO backend_dba;

--
-- Name: bsn_big_encrypted_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.bsn_big_encrypted_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.bsn_big_encrypted_id_seq OWNER TO backend_dba;

--
-- Name: bsn_big_encrypted_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.bsn_big_encrypted_id_seq OWNED BY public.bsn_big_encrypted.id;


--
-- Name: exported; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.exported (
    vaccinations_id bigint NOT NULL,
    exported_at timestamp(0) without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    recipient character varying(255) NOT NULL,
    initiator character varying(255) NOT NULL
);


ALTER TABLE public.exported OWNER TO backend_dba;--
-- Name: failed_registrations; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.failed_registrations (
    id bigint NOT NULL,
    external_id uuid,
    source character varying(20) NOT NULL,
    error text NOT NULL,
    exception text,
    payload json,
    handled boolean DEFAULT false,
    notes text,
    failed_at timestamp(0) without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


ALTER TABLE public.failed_registrations OWNER TO backend_dba;

--
-- Name: failed_registrations_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.failed_registrations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.failed_registrations_id_seq OWNER TO backend_dba;

--
-- Name: failed_registrations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.failed_registrations_id_seq OWNED BY public.failed_registrations.id;
--
-- Name: migrations; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.migrations (
    id integer NOT NULL,
    migration character varying(255) NOT NULL,
    batch integer NOT NULL
);


ALTER TABLE public.migrations OWNER TO backend_dba;

--
-- Name: migrations_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.migrations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    MAXVALUE 2147483647
    CACHE 1;


ALTER TABLE public.migrations_id_seq OWNER TO backend_dba;

--
-- Name: migrations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.migrations_id_seq OWNED BY public.migrations.id;


--
-- Name: password_resets; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.password_resets (
    email character varying(255) NOT NULL,
    token character varying(255) NOT NULL,
    created_at timestamp(0) without time zone
);


ALTER TABLE public.password_resets OWNER TO backend_dba;--
-- Name: personal_access_tokens; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.personal_access_tokens (
    id bigint NOT NULL,
    tokenable_type character varying(255) NOT NULL,
    tokenable_id bigint NOT NULL,
    name character varying(255) NOT NULL,
    token character varying(64) NOT NULL,
    abilities text,
    last_used_at timestamp(0) without time zone,
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone
);


ALTER TABLE public.personal_access_tokens OWNER TO backend_dba;

--
-- Name: personal_access_tokens_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.personal_access_tokens_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.personal_access_tokens_id_seq OWNER TO backend_dba;

--
-- Name: personal_access_tokens_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.personal_access_tokens_id_seq OWNED BY public.personal_access_tokens.id;
--
-- Name: processing_metrics; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.processing_metrics (
    id bigint NOT NULL,
    source character varying(20) NOT NULL,
    runtime bigint,
    created_at timestamp(0) without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


ALTER TABLE public.processing_metrics OWNER TO backend_dba;

--
-- Name: processing_metrics_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.processing_metrics_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.processing_metrics_id_seq OWNER TO backend_dba;

--
-- Name: processing_metrics_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.processing_metrics_id_seq OWNED BY public.processing_metrics.id;

--
-- Name: savety_region; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.savety_region (
    region_name_join character varying(126) NOT NULL,
    region_name character varying(126) NOT NULL,
    savety_region_name character varying(50) NOT NULL
);


ALTER TABLE public.savety_region OWNER TO backend_dba;
--
-- Name: sessions; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.sessions (
    id character varying(255) NOT NULL,
    user_id bigint,
    ip_address character varying(45),
    user_agent text,
    payload text NOT NULL,
    last_activity integer NOT NULL
);


ALTER TABLE public.sessions OWNER TO backend_dba;
--
-- Name: team_user; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.team_user (
    id bigint NOT NULL,
    team_id bigint NOT NULL,
    user_id bigint NOT NULL,
    role character varying(255),
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone
);


ALTER TABLE public.team_user OWNER TO backend_dba;

--
-- Name: team_user_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.team_user_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.team_user_id_seq OWNER TO backend_dba;

--
-- Name: team_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.team_user_id_seq OWNED BY public.team_user.id;

--
-- Name: teams; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.teams (
    id bigint NOT NULL,
    user_id bigint NOT NULL,
    name character varying(255) NOT NULL,
    personal_team boolean NOT NULL,
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone
);


ALTER TABLE public.teams OWNER TO backend_dba;

--
-- Name: teams_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.teams_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.teams_id_seq OWNER TO backend_dba;

--
-- Name: teams_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.teams_id_seq OWNED BY public.teams.id;
--
-- Name: users; Type: TABLE; Schema: public; Owner: backend_dba
--

CREATE TABLE public.users (
    id bigint NOT NULL,
    name character varying(255) NOT NULL,
    email character varying(255) NOT NULL,
    email_verified_at timestamp(0) without time zone,
    password character varying(255) NOT NULL,
    remember_token character varying(100),
    current_team_id bigint,
    profile_photo_path text,
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone,
    two_factor_secret text,
    two_factor_recovery_codes text
);


ALTER TABLE public.users OWNER TO backend_dba;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.users_id_seq OWNER TO backend_dba;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;
--
-- Name: vaccinations_id_seq; Type: SEQUENCE; Schema: public; Owner: backend_dba
--

CREATE SEQUENCE public.vaccinations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.vaccinations_id_seq OWNER TO backend_dba;

--
-- Name: vaccinations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: backend_dba
--

ALTER SEQUENCE public.vaccinations_id_seq OWNED BY public.vaccinations.id;


--
-- Name: vw_vaccinations; Type: VIEW; Schema: export_data; Owner: postgres
--

CREATE VIEW export_data.vw_vaccinations AS
 SELECT vaccinations.lot_number,
    vaccinations.vaccine_name,
    vaccinations.agb_code,
    vaccinations.selection_criterion,
    vaccinations.year_of_birth,
    vaccinations.postal_code_digits,
    vaccinations.first_vaccination,
    vaccinations.applicator,
    vaccinations.second_vaccination,
    vaccinations.type_of_identification,
    vaccinations.gender,
    vaccinations.vaccination_location_postal_code_digits,
    vaccinations.region,
    vaccinations.city,
    vaccinations.created_at,
    vaccinations.updated_at
   FROM public.vaccinations;


ALTER TABLE export_data.vw_vaccinations OWNER TO postgres;--
-- Name: vw_administrators; Type: VIEW; Schema: public; Owner: backend_dba
--

CREATE VIEW public.vw_administrators AS
 SELECT administrators.id,
    administrators.name,
    administrators.email,
    administrators.phone,
    administrators.location,
    administrators.street_address,
    administrators.zipcode,
    administrators.country,
    administrators.city,
    administrators.initial_password,
    administrators.otp_url
   FROM public.administrators;


ALTER TABLE public.vw_administrators OWNER TO backend_dba;--
-- Name: vw_vaccinations_pre_today; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_pre_today AS
 SELECT count(v.first_vaccination) AS first_vaccinations,
    count(v.second_vaccination) AS second_vaccinations,
    v.vaccine_name,
        CASE
            WHEN (v.selection_criterion = 1) THEN 'Medisch'::text
            WHEN (v.selection_criterion = 2) THEN 'Beroeps'::text
            WHEN (v.selection_criterion = 3) THEN 'Leeftijd'::text
            ELSE 'Onbekend'::text
        END AS selection_criterion,
    v.gender,
        CASE
            WHEN (public.f_age_label((v.year_of_birth)::integer) IS NULL) THEN 'Onbekend'::character varying
            ELSE public.f_age_label((v.year_of_birth)::integer)
        END AS age_label,
    s.savety_region_name AS safety_region,
    date(v.created_at) AS updateddate,
    v.type_of_identification,
        CASE
            WHEN (v.first_vaccination IS NOT NULL) THEN v.first_vaccination
            ELSE v.second_vaccination
        END AS vaccinationdate,
    CURRENT_TIMESTAMP AS view_creation_date
   FROM (public.vaccinations v
     LEFT JOIN public.savety_region s ON ((COALESCE(upper((v.region)::text), 'Onbekend'::text) = (s.region_name_join)::text)))
  WHERE (((v.created_at)::date < CURRENT_DATE) OR (v.created_at IS NULL))
  GROUP BY v.vaccine_name, v.selection_criterion, v.gender,
        CASE
            WHEN (public.f_age_label((v.year_of_birth)::integer) IS NULL) THEN 'Onbekend'::character varying
            ELSE public.f_age_label((v.year_of_birth)::integer)
        END, s.savety_region_name, (date(v.created_at)), v.type_of_identification,
        CASE
            WHEN (v.first_vaccination IS NOT NULL) THEN v.first_vaccination
            ELSE v.second_vaccination
        END
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_pre_today OWNER TO backend_dba;--
-- Name: vw_vaccinations_today_new; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_today_new AS
 SELECT count(v.first_vaccination) AS first_vaccinations,
    count(v.second_vaccination) AS second_vaccinations,
    v.vaccine_name,
        CASE
            WHEN (v.selection_criterion = 1) THEN 'Medisch'::text
            WHEN (v.selection_criterion = 2) THEN 'Beroeps'::text
            WHEN (v.selection_criterion = 3) THEN 'Leeftijd'::text
            ELSE 'Onbekend'::text
        END AS selection_criterion,
    v.gender,
        CASE
            WHEN (public.f_age_label((v.year_of_birth)::integer) IS NULL) THEN 'Onbekend'::character varying
            ELSE public.f_age_label((v.year_of_birth)::integer)
        END AS age_label,
    s.savety_region_name AS safety_region,
    date(v.created_at) AS updateddate,
    v.type_of_identification,
        CASE
            WHEN (v.first_vaccination IS NOT NULL) THEN v.first_vaccination
            ELSE v.second_vaccination
        END AS vaccinationdate,
    CURRENT_TIMESTAMP AS view_creation_date
   FROM (public.vaccinations v
     LEFT JOIN public.savety_region s ON ((COALESCE(upper((v.region)::text), 'Onbekend'::text) = (s.region_name_join)::text)))
  WHERE ((v.created_at)::date >= CURRENT_DATE)
  GROUP BY v.vaccine_name, v.selection_criterion, v.gender,
        CASE
            WHEN (public.f_age_label((v.year_of_birth)::integer) IS NULL) THEN 'Onbekend'::character varying
            ELSE public.f_age_label((v.year_of_birth)::integer)
        END, s.savety_region_name, (date(v.created_at)), v.type_of_identification,
        CASE
            WHEN (v.first_vaccination IS NOT NULL) THEN v.first_vaccination
            ELSE v.second_vaccination
        END
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_today_new OWNER TO backend_dba;--
-- Name: vw_vaccinations_info; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_info AS
 SELECT vw_vaccinations_pre_today.first_vaccinations,
    vw_vaccinations_pre_today.second_vaccinations,
    vw_vaccinations_pre_today.vaccine_name,
    vw_vaccinations_pre_today.selection_criterion,
    vw_vaccinations_pre_today.gender,
    vw_vaccinations_pre_today.age_label,
        CASE
            WHEN (vw_vaccinations_pre_today.safety_region IS NULL) THEN 'Onbekend'::character varying
            ELSE vw_vaccinations_pre_today.safety_region
        END AS safety_region,
    vw_vaccinations_pre_today.updateddate,
    vw_vaccinations_pre_today.type_of_identification,
    vw_vaccinations_pre_today.vaccinationdate,
    vw_vaccinations_pre_today.view_creation_date
   FROM public.vw_vaccinations_pre_today
UNION
 SELECT vw_vaccinations_today_new.first_vaccinations,
    vw_vaccinations_today_new.second_vaccinations,
    vw_vaccinations_today_new.vaccine_name,
    vw_vaccinations_today_new.selection_criterion,
    vw_vaccinations_today_new.gender,
    vw_vaccinations_today_new.age_label,
        CASE
            WHEN (vw_vaccinations_today_new.safety_region IS NULL) THEN 'Onbekend'::character varying
            ELSE vw_vaccinations_today_new.safety_region
        END AS safety_region,
    vw_vaccinations_today_new.updateddate,
    vw_vaccinations_today_new.type_of_identification,
    vw_vaccinations_today_new.vaccinationdate,
    vw_vaccinations_today_new.view_creation_date
   FROM public.vw_vaccinations_today_new
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_info OWNER TO backend_dba;
--
-- Name: vw_vaccinations_lastweek; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_lastweek AS
 SELECT vaccinations.lot_number,
    vaccinations.vaccine_name,
    vaccinations.agb_code,
    vaccinations.selection_criterion,
    vaccinations.year_of_birth,
        CASE
            WHEN (vaccinations.first_vaccination IS NOT NULL) THEN vaccinations.first_vaccination
            ELSE vaccinations.second_vaccination
        END AS vaccination_date,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision)) AS leeftijd,
    vaccinations.postal_code_digits,
    vaccinations.first_vaccination,
    vaccinations.type_of_identification,
    vaccinations.second_vaccination,
    vaccinations.gender,
    vaccinations.vaccination_location_postal_code_digits,
    vaccinations.region,
    vaccinations.city,
    vaccinations.created_at,
    vaccinations.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vaccinations
  WHERE ((vaccinations.created_at)::date >= (CURRENT_DATE - 7))
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_lastweek OWNER TO backend_dba;--
-- Name: vw_vaccinations_static_pre_week; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_static_pre_week AS
 SELECT vaccinations.lot_number,
    vaccinations.vaccine_name,
    vaccinations.agb_code,
    vaccinations.selection_criterion,
    vaccinations.year_of_birth,
        CASE
            WHEN (vaccinations.first_vaccination IS NOT NULL) THEN vaccinations.first_vaccination
            ELSE vaccinations.second_vaccination
        END AS vaccination_date,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vaccinations.year_of_birth)::double precision)) AS leeftijd,
    vaccinations.postal_code_digits,
    vaccinations.first_vaccination,
    vaccinations.type_of_identification,
    vaccinations.second_vaccination,
    vaccinations.gender,
    vaccinations.vaccination_location_postal_code_digits,
    vaccinations.region,
    vaccinations.city,
    vaccinations.created_at,
    vaccinations.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vaccinations
  WHERE ((vaccinations.created_at)::date < (CURRENT_DATE - 7))
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_static_pre_week OWNER TO backend_dba;--
-- Name: vw_vaccinations_static; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_static AS
 SELECT vw_vaccinations_lastweek.lot_number,
    vw_vaccinations_lastweek.vaccine_name,
    vw_vaccinations_lastweek.agb_code,
    vw_vaccinations_lastweek.selection_criterion,
    vw_vaccinations_lastweek.year_of_birth,
    vw_vaccinations_lastweek.vaccination_date,
    vw_vaccinations_lastweek.geboorte_range,
    vw_vaccinations_lastweek.leeftijd,
    vw_vaccinations_lastweek.postal_code_digits,
    vw_vaccinations_lastweek.first_vaccination,
    vw_vaccinations_lastweek.type_of_identification,
    vw_vaccinations_lastweek.second_vaccination,
    vw_vaccinations_lastweek.gender,
    vw_vaccinations_lastweek.vaccination_location_postal_code_digits,
    vw_vaccinations_lastweek.region,
    vw_vaccinations_lastweek.city,
    vw_vaccinations_lastweek.created_at,
    vw_vaccinations_lastweek.updated_at,
    vw_vaccinations_lastweek.view_created_at
   FROM public.vw_vaccinations_lastweek
UNION
 SELECT vw_vaccinations_static_pre_week.lot_number,
    vw_vaccinations_static_pre_week.vaccine_name,
    vw_vaccinations_static_pre_week.agb_code,
    vw_vaccinations_static_pre_week.selection_criterion,
    vw_vaccinations_static_pre_week.year_of_birth,
    vw_vaccinations_static_pre_week.vaccination_date,
    vw_vaccinations_static_pre_week.geboorte_range,
    vw_vaccinations_static_pre_week.leeftijd,
    vw_vaccinations_static_pre_week.postal_code_digits,
    vw_vaccinations_static_pre_week.first_vaccination,
    vw_vaccinations_static_pre_week.type_of_identification,
    vw_vaccinations_static_pre_week.second_vaccination,
    vw_vaccinations_static_pre_week.gender,
    vw_vaccinations_static_pre_week.vaccination_location_postal_code_digits,
    vw_vaccinations_static_pre_week.region,
    vw_vaccinations_static_pre_week.city,
    vw_vaccinations_static_pre_week.created_at,
    vw_vaccinations_static_pre_week.updated_at,
    vw_vaccinations_static_pre_week.view_created_at
   FROM public.vw_vaccinations_static_pre_week
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_static OWNER TO backend_dba;--
-- Name: vw_vaccinations_today; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_today AS
 SELECT vw_vaccinations_static.lot_number,
    vw_vaccinations_static.vaccine_name,
    vw_vaccinations_static.agb_code,
    vw_vaccinations_static.selection_criterion,
    vw_vaccinations_static.year_of_birth,
    vw_vaccinations_static.vaccination_date,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision)) AS leeftijd,
    vw_vaccinations_static.postal_code_digits,
    vw_vaccinations_static.first_vaccination,
    vw_vaccinations_static.type_of_identification,
    vw_vaccinations_static.second_vaccination,
    vw_vaccinations_static.gender,
    vw_vaccinations_static.vaccination_location_postal_code_digits,
    vw_vaccinations_static.region,
    vw_vaccinations_static.city,
    vw_vaccinations_static.created_at,
    vw_vaccinations_static.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vw_vaccinations_static
  WHERE (vw_vaccinations_static.vaccination_date > (CURRENT_DATE - 1))
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_today OWNER TO backend_dba;--
-- Name: vw_vaccinations_yesterday; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_yesterday AS
 SELECT vw_vaccinations_static.lot_number,
    vw_vaccinations_static.vaccine_name,
    vw_vaccinations_static.agb_code,
    vw_vaccinations_static.selection_criterion,
    vw_vaccinations_static.year_of_birth,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision)) AS leeftijd,
    vw_vaccinations_static.postal_code_digits,
    vw_vaccinations_static.first_vaccination,
    vw_vaccinations_static.type_of_identification,
    vw_vaccinations_static.second_vaccination,
    vw_vaccinations_static.gender,
    vw_vaccinations_static.vaccination_location_postal_code_digits,
    vw_vaccinations_static.region,
    vw_vaccinations_static.city,
    vw_vaccinations_static.created_at,
    vw_vaccinations_static.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vw_vaccinations_static
  WHERE ((vw_vaccinations_static.vaccination_date > (CURRENT_DATE - 2)) AND (vw_vaccinations_static.vaccination_date < CURRENT_DATE))
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_yesterday OWNER TO backend_dba;--
-- Name: vw_vaccinations_last_2_days; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_last_2_days AS
 SELECT vw_vaccinations_today.lot_number,
    vw_vaccinations_today.vaccine_name,
    vw_vaccinations_today.agb_code,
    vw_vaccinations_today.selection_criterion,
    vw_vaccinations_today.year_of_birth,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_today.year_of_birth)::double precision)) AS leeftijd,
    vw_vaccinations_today.postal_code_digits,
    vw_vaccinations_today.first_vaccination,
    vw_vaccinations_today.type_of_identification,
    vw_vaccinations_today.second_vaccination,
    vw_vaccinations_today.gender,
    vw_vaccinations_today.vaccination_location_postal_code_digits,
    vw_vaccinations_today.region,
    vw_vaccinations_today.city,
    vw_vaccinations_today.created_at,
    vw_vaccinations_today.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vw_vaccinations_today
UNION
 SELECT vw_vaccinations_yesterday.lot_number,
    vw_vaccinations_yesterday.vaccine_name,
    vw_vaccinations_yesterday.agb_code,
    vw_vaccinations_yesterday.selection_criterion,
    vw_vaccinations_yesterday.year_of_birth,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_yesterday.year_of_birth)::double precision)) AS leeftijd,
    vw_vaccinations_yesterday.postal_code_digits,
    vw_vaccinations_yesterday.first_vaccination,
    vw_vaccinations_yesterday.type_of_identification,
    vw_vaccinations_yesterday.second_vaccination,
    vw_vaccinations_yesterday.gender,
    vw_vaccinations_yesterday.vaccination_location_postal_code_digits,
    vw_vaccinations_yesterday.region,
    vw_vaccinations_yesterday.city,
    vw_vaccinations_yesterday.created_at,
    vw_vaccinations_yesterday.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vw_vaccinations_yesterday
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_last_2_days OWNER TO backend_dba;--
-- Name: vw_vaccinations_lastweek_days; Type: MATERIALIZED VIEW; Schema: public; Owner: backend_dba
--

CREATE MATERIALIZED VIEW public.vw_vaccinations_lastweek_days AS
 SELECT vw_vaccinations_static.lot_number,
    vw_vaccinations_static.vaccine_name,
    vw_vaccinations_static.agb_code,
    vw_vaccinations_static.selection_criterion,
    vw_vaccinations_static.year_of_birth,
        CASE
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (10)::double precision) THEN '100+'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (9)::double precision) THEN '90-99'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (8)::double precision) THEN '80-89'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (7)::double precision) THEN '70-79'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (6)::double precision) THEN '60-69'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (5)::double precision) THEN '50-59'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (4)::double precision) THEN '40-49'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (3)::double precision) THEN '30-39'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (2)::double precision) THEN '20-29'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (1)::double precision) THEN '10-19'::text
            WHEN ((floor(((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision) / (10)::double precision)) + (1)::double precision) > (0)::double precision) THEN '0-9'::text
            ELSE NULL::text
        END AS geboorte_range,
    floor((date_part('year'::text, CURRENT_DATE) - (vw_vaccinations_static.year_of_birth)::double precision)) AS leeftijd,
    vw_vaccinations_static.postal_code_digits,
    vw_vaccinations_static.first_vaccination,
    vw_vaccinations_static.type_of_identification,
    vw_vaccinations_static.second_vaccination,
    vw_vaccinations_static.gender,
    vw_vaccinations_static.vaccination_location_postal_code_digits,
    vw_vaccinations_static.region,
    vw_vaccinations_static.city,
    vw_vaccinations_static.created_at,
    vw_vaccinations_static.updated_at,
    CURRENT_TIMESTAMP AS view_created_at
   FROM public.vw_vaccinations_static
  WHERE ((vw_vaccinations_static.vaccination_date >= (CURRENT_DATE - 7)) AND (vw_vaccinations_static.vaccination_date < CURRENT_DATE))
  WITH NO DATA;


ALTER TABLE public.vw_vaccinations_lastweek_days OWNER TO backend_dba;
--
-- Name: idx_account_requests_external_id; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_account_requests_external_id ON public.account_requests USING btree (external_id);


--
-- Name: idx_administators_email; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE UNIQUE INDEX idx_administators_email ON public.administrators USING btree (lower((email)::text));


--
-- Name: idx_administrators_name; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_administrators_name ON public.administrators USING btree (name);


--
-- Name: idx_users_email; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE UNIQUE INDEX idx_users_email ON public.users USING btree (lower((email)::text));


--
-- Name: idx_vaccinations_abg_code; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_abg_code ON public.vaccinations USING btree (agb_code);


--
-- Name: idx_vaccinations_applicator; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_applicator ON public.vaccinations USING btree (applicator);


--
-- Name: idx_vaccinations_first_vaccination; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_first_vaccination ON public.vaccinations USING btree (first_vaccination);


--
-- Name: idx_vaccinations_gender; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_gender ON public.vaccinations USING btree (gender);


--
-- Name: idx_vaccinations_postal_code_digits; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_postal_code_digits ON public.vaccinations USING btree (postal_code_digits);


--
-- Name: idx_vaccinations_second_vaccination; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_second_vaccination ON public.vaccinations USING btree (second_vaccination);


--
-- Name: idx_vaccinations_selection_criterion; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_selection_criterion ON public.vaccinations USING btree (selection_criterion);


--
-- Name: idx_vaccinations_vaccination_location_postal_code_digits; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_vaccination_location_postal_code_digits ON public.vaccinations USING btree (vaccination_location_postal_code_digits);


--
-- Name: idx_vaccinations_vaccine_name; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_vaccine_name ON public.vaccinations USING btree (vaccine_name);


--
-- Name: idx_vaccinations_year_of_birth; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX idx_vaccinations_year_of_birth ON public.vaccinations USING btree (year_of_birth);


--
-- Name: password_resets_email_index; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX password_resets_email_index ON public.password_resets USING btree (email);


--
-- Name: personal_access_tokens_tokenable_type_tokenable_id_index; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX personal_access_tokens_tokenable_type_tokenable_id_index ON public.personal_access_tokens USING btree (tokenable_type, tokenable_id);


--
-- Name: sessions_last_activity_index; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX sessions_last_activity_index ON public.sessions USING btree (last_activity);


--
-- Name: sessions_user_id_index; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX sessions_user_id_index ON public.sessions USING btree (user_id);


--
-- Name: teams_user_id_index; Type: INDEX; Schema: public; Owner: backend_dba
--

CREATE INDEX teams_user_id_index ON public.teams USING btree (user_id);
--
-- Name: bsn_big_encrypted id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.bsn_big_encrypted ALTER COLUMN id SET DEFAULT nextval('public.bsn_big_encrypted_id_seq'::regclass);


--
-- Name: failed_registrations id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.failed_registrations ALTER COLUMN id SET DEFAULT nextval('public.failed_registrations_id_seq'::regclass);


--
-- Name: migrations id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.migrations ALTER COLUMN id SET DEFAULT nextval('public.migrations_id_seq'::regclass);


--
-- Name: personal_access_tokens id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.personal_access_tokens ALTER COLUMN id SET DEFAULT nextval('public.personal_access_tokens_id_seq'::regclass);


--
-- Name: processing_metrics id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.processing_metrics ALTER COLUMN id SET DEFAULT nextval('public.processing_metrics_id_seq'::regclass);


--
-- Name: team_user id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.team_user ALTER COLUMN id SET DEFAULT nextval('public.team_user_id_seq'::regclass);


--
-- Name: teams id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.teams ALTER COLUMN id SET DEFAULT nextval('public.teams_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: vaccinations id; Type: DEFAULT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.vaccinations ALTER COLUMN id SET DEFAULT nextval('public.vaccinations_id_seq'::regclass);


--
-- Name: account_requests account_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.account_requests
    ADD CONSTRAINT account_requests_pkey PRIMARY KEY (id);


--
-- Name: administrators administrators_email_unique; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.administrators
    ADD CONSTRAINT administrators_email_unique UNIQUE (email);


--
-- Name: administrators administrators_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.administrators
    ADD CONSTRAINT administrators_pkey PRIMARY KEY (id);


--
-- Name: bsn_big_encrypted bsn_big_encrypted_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.bsn_big_encrypted
    ADD CONSTRAINT bsn_big_encrypted_pkey PRIMARY KEY (id);


--
-- Name: exported exported_pke; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.exported
    ADD CONSTRAINT exported_pke PRIMARY KEY (vaccinations_id, exported_at);


--
-- Name: failed_registrations failed_registrations_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.failed_registrations
    ADD CONSTRAINT failed_registrations_pkey PRIMARY KEY (id);


--
-- Name: migrations migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.migrations
    ADD CONSTRAINT migrations_pkey PRIMARY KEY (id);


--
-- Name: personal_access_tokens personal_access_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.personal_access_tokens
    ADD CONSTRAINT personal_access_tokens_pkey PRIMARY KEY (id);


--
-- Name: personal_access_tokens personal_access_tokens_token_unique; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.personal_access_tokens
    ADD CONSTRAINT personal_access_tokens_token_unique UNIQUE (token);


--
-- Name: processing_metrics processing_metrics_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.processing_metrics
    ADD CONSTRAINT processing_metrics_pkey PRIMARY KEY (id);


--
-- Name: savety_region savety_region_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.savety_region
    ADD CONSTRAINT savety_region_pkey PRIMARY KEY (region_name_join);


--
-- Name: sessions sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.sessions
    ADD CONSTRAINT sessions_pkey PRIMARY KEY (id);


--
-- Name: team_user team_user_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.team_user
    ADD CONSTRAINT team_user_pkey PRIMARY KEY (id);


--
-- Name: team_user team_user_team_id_user_id_unique; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.team_user
    ADD CONSTRAINT team_user_team_id_user_id_unique UNIQUE (team_id, user_id);


--
-- Name: teams teams_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.teams
    ADD CONSTRAINT teams_pkey PRIMARY KEY (id);


--
-- Name: users users_email_unique; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_unique UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: vaccinations vaccinations_digest_key; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.vaccinations
    ADD CONSTRAINT vaccinations_digest_key UNIQUE (digest);


--
-- Name: vaccinations vaccinations_pkey; Type: CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.vaccinations
    ADD CONSTRAINT vaccinations_pkey PRIMARY KEY (id);


--
-- Name: account_requests account_request_administrator_id_foreign; Type: FK CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.account_requests
    ADD CONSTRAINT account_request_administrator_id_foreign FOREIGN KEY (administrator_id) REFERENCES public.administrators(id);


--
-- Name: administrators administrators_user_id_foreign; Type: FK CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.administrators
    ADD CONSTRAINT administrators_user_id_foreign FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: exported exported_vaccinations_id_foreign; Type: FK CONSTRAINT; Schema: public; Owner: backend_dba
--

ALTER TABLE ONLY public.exported
    ADD CONSTRAINT exported_vaccinations_id_foreign FOREIGN KEY (vaccinations_id) REFERENCES public.vaccinations(id);
--
-- Name: FUNCTION f_age_label(p_year_of_birth integer); Type: ACL; Schema: public; Owner: backend_dba
--

REVOKE ALL ON FUNCTION public.f_age_label(p_year_of_birth integer) FROM PUBLIC;
GRANT ALL ON FUNCTION public.f_age_label(p_year_of_birth integer) TO keiko_2;


--
-- Name: TABLE vaccinations; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.vaccinations TO keiko;
GRANT ALL ON TABLE public.vaccinations TO zeiko;


--
-- Name: TABLE account_requests; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.account_requests TO keiko_2;
GRANT ALL ON TABLE public.account_requests TO zeiko;


--
-- Name: TABLE administrators; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.administrators TO keiko;
GRANT ALL ON TABLE public.administrators TO zeiko;
GRANT SELECT,INSERT,REFERENCES,DELETE,UPDATE ON TABLE public.administrators TO keiko_2;


--
-- Name: SEQUENCE administrators_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.administrators_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.administrators_id_seq TO keiko;
GRANT ALL ON SEQUENCE public.administrators_id_seq TO keiko_2;


--
-- Name: TABLE bsn_big; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.bsn_big TO zeiko;


--
-- Name: TABLE bsn_big_encrypted; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.bsn_big_encrypted TO zeiko;


--
-- Name: SEQUENCE bsn_big_encrypted_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.bsn_big_encrypted_id_seq TO zeiko;


--
-- Name: TABLE exported; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT INSERT ON TABLE public.exported TO keiko;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.exported TO zeiko;


--
-- Name: TABLE failed_registrations; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.failed_registrations TO zeiko;
GRANT ALL ON TABLE public.failed_registrations TO keiko;
GRANT ALL ON TABLE public.failed_registrations TO keiko_2;


--
-- Name: SEQUENCE failed_registrations_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.failed_registrations_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.failed_registrations_id_seq TO keiko;


--
-- Name: TABLE migrations; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.migrations TO keiko;
GRANT ALL ON TABLE public.migrations TO zeiko;


--
-- Name: SEQUENCE migrations_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.migrations_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.migrations_id_seq TO keiko;


--
-- Name: TABLE password_resets; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.password_resets TO keiko;
GRANT ALL ON TABLE public.password_resets TO zeiko;


--
-- Name: TABLE personal_access_tokens; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.personal_access_tokens TO keiko;
GRANT ALL ON TABLE public.personal_access_tokens TO zeiko;


--
-- Name: SEQUENCE personal_access_tokens_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.personal_access_tokens_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.personal_access_tokens_id_seq TO keiko;


--
-- Name: TABLE processing_metrics; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.processing_metrics TO zeiko;
GRANT ALL ON TABLE public.processing_metrics TO keiko;
GRANT ALL ON TABLE public.processing_metrics TO keiko_2;


--
-- Name: SEQUENCE processing_metrics_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.processing_metrics_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.processing_metrics_id_seq TO keiko;


--
-- Name: TABLE sessions; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.sessions TO keiko;
GRANT ALL ON TABLE public.sessions TO zeiko;


--
-- Name: TABLE team_user; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.team_user TO keiko;
GRANT ALL ON TABLE public.team_user TO zeiko;


--
-- Name: SEQUENCE team_user_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.team_user_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.team_user_id_seq TO keiko;


--
-- Name: TABLE teams; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.teams TO keiko;
GRANT ALL ON TABLE public.teams TO zeiko;


--
-- Name: SEQUENCE teams_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.teams_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.teams_id_seq TO keiko;


--
-- Name: TABLE users; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON TABLE public.users TO keiko;
GRANT ALL ON TABLE public.users TO zeiko;


--
-- Name: SEQUENCE users_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.users_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.users_id_seq TO keiko;


--
-- Name: SEQUENCE vaccinations_id_seq; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT ALL ON SEQUENCE public.vaccinations_id_seq TO zeiko;
GRANT ALL ON SEQUENCE public.vaccinations_id_seq TO keiko;


--
-- Name: TABLE vw_administrators; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_administrators TO keiko_2;


--
-- Name: TABLE vw_vaccinations_info; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_info TO keiko_2;


--
-- Name: TABLE vw_vaccinations_lastweek; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_lastweek TO keiko_2;


--
-- Name: TABLE vw_vaccinations_static; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_static TO keiko_2;


--
-- Name: TABLE vw_vaccinations_today; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_today TO keiko_2;


--
-- Name: TABLE vw_vaccinations_yesterday; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_yesterday TO keiko_2;


--
-- Name: TABLE vw_vaccinations_last_2_days; Type: ACL; Schema: public; Owner: backend_dba
--

GRANT SELECT ON TABLE public.vw_vaccinations_last_2_days TO keiko_2;

--
-- Role memberships
--

GRANT keiko_rw TO keiko_2 GRANTED BY postgres;
ALTER TABLE public.vaccinations ADD validated BOOLEAN DEFAULT FALSE;ALTER TABLE public.vaccinations ALTER COLUMN validated SET DEFAULT NULL;ALTER TABLE public.vaccinations ADD version character varying(32) DEFAULT NULL;alter table savety_region
  add column number_of_residents bigint;

update savety_region
   set number_of_residents = 493682
 where savety_region_name = 'Drenthe';

update savety_region
   set number_of_residents = 1070613
 where savety_region_name = 'Amsterdam-Amstelland';

update savety_region
   set number_of_residents = 827740
 where savety_region_name = 'Noord- en Oost-Gelderland';

update savety_region
   set number_of_residents = 649962
 where savety_region_name like 'Frys%';

update savety_region
   set number_of_residents = 459373
 where savety_region_name = 'Zuid-Holland-Zuid';

update savety_region
   set number_of_residents = 1323450
 where savety_region_name = 'Rotterdam-Rijnmond';

update savety_region
   set number_of_residents = 662750
 where savety_region_name = 'Noord-Holland-Noord';

update savety_region
   set number_of_residents = 631067
 where savety_region_name = 'Twente';

update savety_region
   set number_of_residents = 423028
 where savety_region_name = 'Flevoland';

update savety_region
   set number_of_residents = 808866
 where savety_region_name = 'Hollands Midden';

update savety_region
   set number_of_residents = 1119100
 where savety_region_name = 'Midden- en West-Brabant';

update savety_region
   set number_of_residents = 1354842
 where savety_region_name = 'Utrecht';

update savety_region
   set number_of_residents = 585876
 where savety_region_name = 'Groningen';

update savety_region
   set number_of_residents = 696629
 where savety_region_name = 'Gelderland-Midden';

update savety_region
   set number_of_residents = 780624
 where savety_region_name = 'Brabant-Zuidoost';

update savety_region
   set number_of_residents = 597191
 where savety_region_name = 'Limburg-Zuid';

 update savety_region
   set number_of_residents = 339187
 where savety_region_name = 'Zaanstreek-Waterland';

 update savety_region
   set number_of_residents = 520017
 where savety_region_name = 'Limburg-Noord';

 update savety_region
   set number_of_residents = 561599
 where savety_region_name = 'Gelderland-Zuid';

 update savety_region
   set number_of_residents = 663262
 where savety_region_name = 'Brabant-Noord';

 update savety_region
   set number_of_residents = 549950
 where savety_region_name = 'Kennemerland';

  update savety_region
   set number_of_residents = 257075
 where savety_region_name = 'Gooi en Vechtstreek';

 update savety_region
   set number_of_residents = 383492
 where savety_region_name = 'Zeeland';

 update savety_region
   set number_of_residents = 531345
 where savety_region_name = 'IJsselland';

 update savety_region
   set number_of_residents = 1117038
 where savety_region_name = 'Haaglanden';
update savety_region
   set number_of_residents = -1
   where savety_region_name = 'Onbekend';

drop materialized view if exists vw_vaccinations_info cascade;
drop materialized view if exists vw_vaccinations_today_new cascade;
drop materialized view if exists vw_vaccinations_pre_today cascade;

create  materialized view vw_vaccinations_pre_today  as select
  count(first_vaccination) as first_vaccinations,
  count(second_vaccination) as second_vaccinations,
  vaccine_name,
  case
       when selection_criterion = 1 then 'Medisch'
       when selection_criterion = 2 then 'Beroeps'
       when selection_criterion = 3 then 'Leeftijd'
       else 'Onbekend' end  as selection_criterion,
  gender,
  case when f_age_label ( year_of_birth) is null then 'Onbekend' else f_age_label ( year_of_birth) end  as age_label,
  s.savety_region_name as safety_region,
  coalesce(number_of_residents,-1) as number_of_residents,
  date(created_at) as updateddate,
  type_of_identification,
  case when first_vaccination is not null then first_vaccination else  second_vaccination end as vaccinationdate
  ,current_timestamp as view_creation_date
from
   public.vaccinations v
     left join savety_region s on coalesce(upper(v.region), 'Onbekend') = s.region_name_join
where created_at::date < current_date
group by
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  safety_region,
  number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate;

create  materialized view vw_vaccinations_today_new  as select
  count(first_vaccination) as first_vaccinations,
  count(second_vaccination) as second_vaccinations,
  vaccine_name,
  case
       when selection_criterion = 1 then 'Medisch'
       when selection_criterion = 2 then 'Beroeps'
       when selection_criterion = 3 then 'Leeftijd'
       else 'Onbekend'  end as selection_criterion,
  gender,
  case when f_age_label ( year_of_birth) is null then 'Onbekend' else f_age_label ( year_of_birth) end  as age_label,
  s.savety_region_name  as safety_region,
  coalesce(number_of_residents,-1) as number_of_residents,
  date(created_at) as updateddate,
  type_of_identification,
  case when first_vaccination is not null then first_vaccination else  second_vaccination end as vaccinationdate
  ,current_timestamp as view_creation_date
from
   public.vaccinations v
     left join savety_region s on coalesce(upper(v.region), 'Onbekend') = s.region_name_join
where created_at::date >= current_date
group by
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  safety_region,
  number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate;

create  materialized view vw_vaccinations_info  as
select
  first_vaccinations,
  second_vaccinations,
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  case when safety_region is null then 'Onbekend' else safety_region end as safety_region,
  case when number_of_residents is null then -1::bigint  else number_of_residents::bigint end as number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate,
  view_creation_date
 from vw_vaccinations_pre_today
union
select
  first_vaccinations,
  second_vaccinations,
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  case when safety_region is null then 'Onbekend' else safety_region end as safety_region,
  case when number_of_residents is null then -1::bigint  else number_of_residents::bigint end as number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate,
  view_creation_date
from vw_vaccinations_today_new;

alter materialized view vw_vaccinations_info owner to backend_dba;
alter materialized view vw_vaccinations_today_new owner to backend_dba;
alter materialized view vw_vaccinations_pre_today owner to backend_dba;

grant select on vw_vaccinations_info to keiko_2;
--- Datum : 06-02-2021
--- Waarom:  Keiko 2 / Issue_40
--- Wie : Anne Jan
--- Meekijken : Anne Jan

drop materialized view if exists vw_vaccinations_info cascade;
drop materialized view if exists vw_vaccinations_today_new cascade;
drop materialized view if exists vw_vaccinations_pre_today cascade;

create  materialized view vw_vaccinations_pre_today  as select
  count(first_vaccination) as first_vaccinations,
  count(second_vaccination) as second_vaccinations,
  vaccine_name,
  case
       when selection_criterion = 1 then 'Medisch'
       when selection_criterion = 2 then 'Beroeps'
       when selection_criterion = 3 then 'Leeftijd'
       else 'Onbekend' end  as selection_criterion,
  gender,
  case when f_age_label ( year_of_birth) is null then 'Onbekend' else f_age_label ( year_of_birth) end  as age_label,
  s.savety_region_name as safety_region,
  coalesce(number_of_residents,-1) as number_of_residents,
  date(created_at) as updateddate,
  type_of_identification,
  case when first_vaccination is not null then first_vaccination else  second_vaccination end as vaccinationdate
  ,current_timestamp as view_creation_date
from
   public.vaccinations v
     left join savety_region s on coalesce(upper(v.region), 'Onbekend') = s.region_name_join
where created_at::date < current_date and validated = true
group by
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  safety_region,
  number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate;

create  materialized view vw_vaccinations_today_new  as select
  count(first_vaccination) as first_vaccinations,
  count(second_vaccination) as second_vaccinations,
  vaccine_name,
  case
       when selection_criterion = 1 then 'Medisch'
       when selection_criterion = 2 then 'Beroeps'
       when selection_criterion = 3 then 'Leeftijd'
       else 'Onbekend'  end as selection_criterion,
  gender,
  case when f_age_label ( year_of_birth) is null then 'Onbekend' else f_age_label ( year_of_birth) end  as age_label,
  s.savety_region_name  as safety_region,
  coalesce(number_of_residents,-1) as number_of_residents,
  date(created_at) as updateddate,
  type_of_identification,
  case when first_vaccination is not null then first_vaccination else  second_vaccination end as vaccinationdate
  ,current_timestamp as view_creation_date
from
   public.vaccinations v
     left join savety_region s on coalesce(upper(v.region), 'Onbekend') = s.region_name_join
where created_at::date >= current_date and validated = true
group by
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  safety_region,
  number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate;

create  materialized view vw_vaccinations_info  as
select
  first_vaccinations,
  second_vaccinations,
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  case when safety_region is null then 'Onbekend' else safety_region end as safety_region,
  case when number_of_residents is null then -1::bigint  else number_of_residents::bigint end as number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate,
  view_creation_date
 from vw_vaccinations_pre_today
union
select
  first_vaccinations,
  second_vaccinations,
  vaccine_name,
  selection_criterion,
  gender,
  age_label,
  case when safety_region is null then 'Onbekend' else safety_region end as safety_region,
  case when number_of_residents is null then -1::bigint  else number_of_residents::bigint end as number_of_residents,
  updateddate,
  type_of_identification,
  vaccinationdate,
  view_creation_date
from vw_vaccinations_today_new;

alter materialized view vw_vaccinations_info owner to backend_dba;
alter materialized view vw_vaccinations_today_new owner to backend_dba;
alter materialized view vw_vaccinations_pre_today owner to backend_dba;

grant select on vw_vaccinations_info to keiko_2;

update vaccinations
   set vaccine_name = 'COVID-19 VACCIN PFIZER INJVLST 0,3ML'
 where vaccine_name = '�COVID-19 VACCIN PFIZER INJVLST 0,3ML�';-- Datum : 2021-02-07
-- Wie : Renze
-- Waarom : Issue 46


CREATE SEQUENCE public.locations_id_seq;
ALTER SEQUENCE public.locations_id_seq OWNER TO backend_dba;

CREATE TABLE public.locations
(
    id bigint NOT NULL DEFAULT nextval('locations_id_seq'::regclass),
    location text NOT NULL,
    pc2 text NOT NULL,
    PRIMARY KEY (id)
);

ALTER TABLE public.locations OWNER to backend_dba;

GRANT SELECT ON TABLE public.locations TO zeiko;

GRANT INSERT,UPDATE, DELETE  ON TABLE public.locations TO keiko;

GRANT ALL ON SEQUENCE public.locations_id_seq to keiko;
-- Datum : 2021-02-07
-- Wie : Renze
-- Waarom : Issue 47

CREATE SEQUENCE public.vaccine_batches_id_seq;
ALTER SEQUENCE public.vaccine_batches_id_seq OWNER TO backend_dba;

CREATE TABLE public.vaccine_batches
(
    id bigint NOT NULL DEFAULT nextval('vaccine_batches_id_seq'::regclass),
    hpk_code character varying(255) NOT NULL,
    product_name character varying(255) NOT NULL,
    lot_number character varying(255) NOT NULL,
    entry_date date NOT NULL,
    expiration_date date NOT NULL,
    created_at timestamp(0) without time zone,
    updated_at timestamp(0) without time zone,
    CONSTRAINT vaccine_batches_pkey PRIMARY KEY (id)
);

ALTER TABLE public.vaccine_batches OWNER to backend_dba;

GRANT SELECT ON TABLE public.vaccine_batches TO zeiko;

GRANT INSERT, UPDATE, SELECT , DELETE ON TABLE public.vaccine_batches TO keiko;
GRANT ALL ON SEQUENCE public.vaccine_batches_id_seq TO keiko;
-- Datum : 18-02-2021
-- Wie : Anne Jan / Issue #55
-- Waarom : Keiko is vervallen, keiko_2 juiste rechten

REVOKE ALL ON TABLE public.vaccinations FROM keiko;
REVOKE ALL ON TABLE public.administrators FROM keiko;
REVOKE ALL ON SEQUENCE public.administrators_id_seq FROM keiko;
REVOKE INSERT ON TABLE public.exported FROM keiko;
REVOKE ALL ON TABLE public.failed_registrations FROM keiko;
REVOKE ALL ON SEQUENCE public.failed_registrations_id_seq FROM keiko;
REVOKE ALL ON SEQUENCE public.locations_id_seq FROM keiko;
REVOKE INSERT,DELETE,UPDATE ON TABLE public.locations FROM keiko;
REVOKE ALL ON TABLE public.migrations FROM keiko;
REVOKE ALL ON SEQUENCE public.migrations_id_seq FROM zeiko;
REVOKE ALL ON TABLE public.password_resets FROM keiko;
REVOKE ALL ON TABLE public.personal_access_tokens FROM keiko;
REVOKE ALL ON SEQUENCE public.personal_access_tokens_id_seq FROM keiko;
REVOKE ALL ON TABLE public.processing_metrics FROM keiko;
REVOKE ALL ON SEQUENCE public.processing_metrics_id_seq FROM keiko;
REVOKE ALL ON TABLE public.sessions FROM keiko;
REVOKE ALL ON TABLE public.team_user FROM keiko;
REVOKE ALL ON SEQUENCE public.team_user_id_seq FROM keiko;
REVOKE ALL ON TABLE public.teams FROM keiko;
REVOKE ALL ON SEQUENCE public.teams_id_seq FROM keiko;
REVOKE ALL ON TABLE public.users FROM keiko;
REVOKE ALL ON SEQUENCE public.users_id_seq FROM keiko;
REVOKE ALL ON SEQUENCE public.vaccinations_id_seq FROM keiko;
REVOKE ALL ON SEQUENCE public.vaccine_batches_id_seq FROM keiko;
REVOKE ALL ON SEQUENCE public.migrations_id_seq FROM keiko;
REVOKE SELECT,INSERT,DELETE,UPDATE ON TABLE public.vaccine_batches FROM keiko;
--REVOKE ALL ON  public.v_vaccinations FROM keiko;
revoke connect on database backend_db from keiko;

drop user keiko ;

grant insert, update , delete, insert on vaccine_batches to keiko_2;-- Datum : 18-02-2021
-- Wie : Anne Jan / Issue #55
-- Waarom :  keiko_2 juiste rechten


grant insert, update , delete, select  on vaccine_batches to keiko_2;-- Datum : 18-02-2021
-- Wie : Anne Jan / Issue #55
-- Waarom :  keiko_2 juiste rechten


grant ALL  on vaccine_batches_id_seq to keiko_2;do $$
<<first_block>>
declare
  ln_count integer := 0;
begin
   -- Check if the key has the sequencer

   select count(*)
   into ln_count
   from information_schema.columns
   where table_name = 'administrators'
   and column_name = 'id'
   and column_default like 'nextval%' ;
   -- display a message
   raise notice 'The column has no sequence  %', ln_count;

   if ln_count = 0 then
     ALTER TABLE public.administrators ALTER id SET DEFAULT nextval('administrators_id_seq');
   end if;
end first_block $$;

-- Wie: Elger Jonker / Keiko Issue #267 / DB issue #79
-- Datum : 09-02-2021
-- Waarom : Ongebruikt onderdeel van de applicatie opschonen in keiko

ALTER TABLE ONLY public.administrators DROP CONSTRAINT administrators_user_id_foreign;
ALTER TABLE ONLY public.administrators DROP COLUMN user_id;
DROP TABLE public.users ;
DROP TABLE public.team_user ;
DROP TABLE public.teams ;-- Datum : 2021-03-12
-- Wie : Renze
-- Waarom : Issue 85

CREATE SEQUENCE public.inspections_id_seq;
ALTER SEQUENCE public.inspections_id_seq OWNER TO backend_dba;

CREATE TABLE public.inspections
(
    id bigint NOT NULL DEFAULT nextval('inspections_id_seq'::regclass),
    external_id text NOT NULL,
    payload json NOT NULL,
    exported_vaccinations text[] NOT NULL,
    failed boolean NOT NULL,
    PRIMARY KEY (id)
);

ALTER TABLE public.inspections OWNER to backend_dba;

GRANT INSERT ON TABLE public.inspections TO zeiko;
GRANT ALL ON SEQUENCE public.inspections_id_seq to zeiko;
-- Datum : 2021-03-12
-- Wie : Renze
-- Waarom : Issue 86

CREATE SEQUENCE public.registrants_id_seq;
ALTER SEQUENCE public.registrants_id_seq OWNER TO backend_dba;

CREATE TABLE public.registrants
(
    id bigint NOT NULL DEFAULT nextval('registrants_id_seq'::regclass),
    external_id bigint NOT NULL,
    email character varying(255) NOT NULL,
    is_admin boolean NOT NULL,
    created_by bigint,
    active boolean NOT NULL,
    permission_inspections boolean NOT NULL DEFAULT false,
    PRIMARY KEY (id),
    CONSTRAINT registrants_email_unique UNIQUE (email),
	CONSTRAINT registrants_external_id_unique UNIQUE (external_id),
    CONSTRAINT registrants_created_by_foreign FOREIGN KEY (created_by)
        REFERENCES public.registrants (external_id) MATCH SIMPLE
        ON UPDATE NO ACTION
        ON DELETE NO ACTION
);

ALTER TABLE public.registrants OWNER to backend_dba;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.registrants TO zeiko;
GRANT ALL ON SEQUENCE public.registrants_id_seq to zeiko;

GRANT SELECT, UPDATE ON TABLE public.registrants TO keiko_2;
GRANT ALL ON SEQUENCE public.registrants_id_seq to keiko_2;
-- Datum : 2021-03-14
-- Wie : Renze
-- Waarom : Issue 89

ALTER TABLE public.registrants ADD COLUMN permission_inspections_until timestamp without time zone;
-- Datum : 2021-03-14
-- Wie : Anne Jan
-- Waarom : Default bij gender

Alter TABLE vaccinations alter column gender set default 'O';
-- Datum : 2021-03-14
-- Wie : Anne Jan
-- Waarom : Default bij gender kleine letter o

Alter TABLE vaccinations alter column gender set default 'o';

-- Wie: Yvo von Berg / Keiko Issue #25
-- Waarom: Account jobs om zeiko admins te beheren
-- Datum : 30-03-2021

CREATE TYPE public.type_job_type AS ENUM (
    'create',
    'update',
    'activate',
    'deactivate',
    'reset_credentials',
    'clean_initial_credentials'
);

ALTER TYPE public.type_of_ident OWNER TO backend_dba;


CREATE TABLE public.account_jobs (
        id uuid NOT NULL DEFAULT public.uuid_generate_v4(),
        user_id int8 NULL,
        external_id int8 NULL,
        fields_data json NOT NULL,
        user_table varchar(20) NOT NULL,
    response_data json NOT NULL,
    job_type  type_job_type,
    failed bool NOT NULL DEFAULT false,
        resolved_at timestamp(0) NULL,
        created_at timestamp(0) NULL,
        updated_at timestamp(0) NULL
);

ALTER TABLE public.account_jobs OWNER TO backend_dba;

GRANT ALL ON TABLE public.account_jobs TO zeiko;
GRANT ALL ON TABLE public.account_jobs TO keiko_2;

CREATE TABLE public.dossiers (
  note text NULL,
  second_vaccination date NULL,
  first_vaccination date NULL,
  vaccine_name character varying(255) NULL,
  lot_number character varying(255) NULL,
  bsn_external character varying(255) NOT NULL
);