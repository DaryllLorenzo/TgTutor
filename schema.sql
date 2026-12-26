-- tg-tutor: schema consolidado (Fase 1, sin IA).
-- Idempotente: se puede ejecutar cuantas veces quieras.
-- Contrato entre los specs UC-001..UC-006 y el pipeline de ejercicios.

CREATE TABLE IF NOT EXISTS languages (
    code       text PRIMARY KEY,
    name       text NOT NULL,
    is_active  boolean NOT NULL DEFAULT TRUE
);

INSERT INTO languages (code, name, is_active) VALUES
    ('ru', 'Ruso', TRUE),
    ('en', 'Inglés', TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE TABLE IF NOT EXISTS users (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    telegram_id      bigint NOT NULL UNIQUE,
    username         text,
    first_name       text,
    target_language  text NOT NULL DEFAULT 'ru' REFERENCES languages (code),
    ui_language      text NOT NULL DEFAULT 'es',
    timezone         text NOT NULL DEFAULT 'UTC',
    reminder_enabled boolean NOT NULL DEFAULT TRUE,
    reminder_time    time NOT NULL DEFAULT '07:00',
    created_at       timestamptz NOT NULL DEFAULT now(),
    last_seen_at     timestamptz,
    deleted_at       timestamptz,
    -- Gamificación (UC-006)
    xp_total         integer NOT NULL DEFAULT 0,
    current_streak   integer NOT NULL DEFAULT 0,
    longest_streak   integer NOT NULL DEFAULT 0,
    days_practiced   integer NOT NULL DEFAULT 0,
    -- Tarea de escritura asignada y aún no entregada (weekly o libre).
    pending_writing  jsonb,
    -- Consigna de /oracionia (palabras + ayuda) pendiente de respuesta.
    pending_sentence jsonb
);

ALTER TABLE users ADD COLUMN IF NOT EXISTS pending_writing jsonb;
ALTER TABLE users ADD COLUMN IF NOT EXISTS pending_sentence jsonb;

-- Un archivo .md = un set. Metadatos del frontmatter.
CREATE TABLE IF NOT EXISTS exercise_sets (
    set_id     text PRIMARY KEY,
    titulo     text NOT NULL,
    skill      text NOT NULL CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos')),
    lang       text NOT NULL,
    nivel      smallint NOT NULL CHECK (nivel BETWEEN 1 AND 5),
    tags       text[] NOT NULL DEFAULT '{}',
    material   text,
    version    integer NOT NULL DEFAULT 1,
    activo     boolean NOT NULL DEFAULT TRUE,
    -- TRUE = disponible para /practicar. FALSE = sólo por comando propio.
    en_practica boolean NOT NULL DEFAULT TRUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE exercise_sets ADD COLUMN IF NOT EXISTS en_practica boolean NOT NULL DEFAULT TRUE;
ALTER TABLE exercise_sets DROP CONSTRAINT IF EXISTS exercise_sets_skill_check;
ALTER TABLE exercise_sets
    ADD CONSTRAINT exercise_sets_skill_check
    CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos'));

-- Un heading ## <id> = un ejercicio. Lo específico del tipo va en payload (JSONB).
CREATE TABLE IF NOT EXISTS exercises (
    id         text PRIMARY KEY,
    set_id     text NOT NULL REFERENCES exercise_sets (set_id) ON UPDATE CASCADE,
    tipo       text NOT NULL CHECK (tipo IN ('fill_blank', 'multiple_choice', 'multiple_select', 'free_text')),
    skill      text NOT NULL CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos')),
    lang       text NOT NULL,
    nivel      smallint NOT NULL CHECK (nivel BETWEEN 1 AND 5),
    orden      integer NOT NULL,
    prompt     text NOT NULL,
    payload    jsonb NOT NULL DEFAULT '{}'::jsonb,
    tags       text[] NOT NULL DEFAULT '{}',
    activo     boolean NOT NULL DEFAULT TRUE,
    en_practica boolean NOT NULL DEFAULT TRUE,
    version    integer NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE exercises ADD COLUMN IF NOT EXISTS en_practica boolean NOT NULL DEFAULT TRUE;
ALTER TABLE exercises DROP CONSTRAINT IF EXISTS exercises_skill_check;
ALTER TABLE exercises
    ADD CONSTRAINT exercises_skill_check
    CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos'));

-- Migración: la IA (Fase 2) agrega el tipo ai_free_text (texto libre corregido por IA).
ALTER TABLE exercises DROP CONSTRAINT IF EXISTS exercises_tipo_check;
ALTER TABLE exercises
    ADD CONSTRAINT exercises_tipo_check
    CHECK (tipo IN ('fill_blank', 'multiple_choice', 'multiple_select', 'free_text', 'ai_free_text'));

-- Sesión de práctica en curso. Se guarda en BD para que un reinicio o un corte
-- de conexión no haga perder qué ejercicio estaba respondiendo el usuario ni
-- los contadores de la serie de género/plural.
CREATE TABLE IF NOT EXISTS practice_sessions (
    user_id             bigint PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
    mode                text NOT NULL DEFAULT 'practice' CHECK (mode IN ('practice', 'gp', 'sufijos', 'prefijosysufijos')),
    pending_exercise_id text REFERENCES exercises (id) ON UPDATE CASCADE ON DELETE SET NULL,
    selected            integer[] NOT NULL DEFAULT '{}',
    hint_shown          boolean NOT NULL DEFAULT FALSE,
    gp_correct          integer NOT NULL DEFAULT 0,
    gp_wrong            integer NOT NULL DEFAULT 0,
    updated_at          timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE practice_sessions DROP CONSTRAINT IF EXISTS practice_sessions_mode_check;
ALTER TABLE practice_sessions
    ADD CONSTRAINT practice_sessions_mode_check
    CHECK (mode IN ('practice', 'gp', 'sufijos', 'prefijosysufijos'));

-- Repetición espaciada (UC-002). PK compuesta por usuario + ejercicio.
CREATE TABLE IF NOT EXISTS cards (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id        bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    exercise_id    text NOT NULL REFERENCES exercises (id) ON UPDATE CASCADE,
    skill          text NOT NULL,
    lang           text NOT NULL,
    state          text NOT NULL DEFAULT 'new' CHECK (state IN ('new', 'learning', 'review', 'relearning')),
    interval_days  integer NOT NULL DEFAULT 0,
    ease_factor    numeric(4,2) NOT NULL DEFAULT 2.50 CHECK (ease_factor BETWEEN 1.30 AND 2.80),
    repetitions    integer NOT NULL DEFAULT 0,
    lapses         integer NOT NULL DEFAULT 0,
    next_review_at timestamptz,
    last_result    boolean,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, exercise_id)
);

-- UC-002: contadores de intentos/aciertos y retiro por maestría.
ALTER TABLE cards ADD COLUMN IF NOT EXISTS seen_count integer NOT NULL DEFAULT 0;
ALTER TABLE cards ADD COLUMN IF NOT EXISTS correct_count integer NOT NULL DEFAULT 0;
ALTER TABLE cards ADD COLUMN IF NOT EXISTS mastered_at timestamptz;
CREATE INDEX IF NOT EXISTS idx_cards_mastered ON cards (user_id, mastered_at);

-- Un intento por respuesta (UC-005). Se registra ANTES de actualizar la card.
CREATE TABLE IF NOT EXISTS exercise_attempts (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id          bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    exercise_id      text NOT NULL REFERENCES exercises (id) ON UPDATE CASCADE,
    skill            text,
    raw_answer       text,
    normalized_answer text,
    is_correct       boolean NOT NULL,
    answered_at      timestamptz NOT NULL DEFAULT now()
);

-- Migración: la columna skill es nueva; se rellena desde exercises.
ALTER TABLE exercise_attempts ADD COLUMN IF NOT EXISTS skill text;
UPDATE exercise_attempts a SET skill = e.skill
FROM exercises e WHERE e.id = a.exercise_id AND a.skill IS NULL;

-- Backfill UC-002: reconstruye seen_count/correct_count de tarjetas existentes
-- desde el historial de intentos (sólo si aún no tienen contadores).
UPDATE cards c SET
    seen_count = s.n,
    correct_count = s.c
FROM (
    SELECT user_id, exercise_id, count(*) AS n,
           count(*) FILTER (WHERE is_correct) AS c
    FROM exercise_attempts
    GROUP BY user_id, exercise_id
) s
WHERE s.user_id = c.user_id AND s.exercise_id = c.exercise_id
  AND c.seen_count = 0 AND c.correct_count = 0;

-- Backfill UC-002: marca como dominadas las tarjetas que ya cumplen la regla
-- por defecto (mastery_score >= 4, 4+ aciertos, precisión >= 85%, intervalo
-- >= 21 días, ease >= 2.5). Si cambiás los umbrales por entorno, esta
-- migración no los conoce: se recalcula en la próxima revisión.
UPDATE cards SET mastered_at = now()
WHERE mastered_at IS NULL
  AND correct_count >= 4
  AND (seen_count + correct_count) / 2.0 >= 4
  AND correct_count::numeric / GREATEST(seen_count, 1) >= 0.85
  AND interval_days >= 21
  AND ease_factor >= 2.5;

-- Textos largos de escritura (fin de semana / práctica libre).
CREATE TABLE IF NOT EXISTS writing_submissions (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    prompt      text NOT NULL,
    words       text[] NOT NULL DEFAULT '{}',
    min_words   integer NOT NULL,
    text        text NOT NULL,
    word_count  integer NOT NULL,
    missing_words text[] NOT NULL DEFAULT '{}',
    meets_min   boolean NOT NULL,
    skill       text,
    source      text NOT NULL DEFAULT 'free' CHECK (source IN ('free', 'weekly', 'ai')),
    ai_score    integer,
    ai_feedback text,
    ai_corrected text,
    created_at  timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE writing_submissions ADD COLUMN IF NOT EXISTS source text NOT NULL DEFAULT 'free';
ALTER TABLE writing_submissions ADD COLUMN IF NOT EXISTS ai_score integer;
ALTER TABLE writing_submissions ADD COLUMN IF NOT EXISTS ai_feedback text;
ALTER TABLE writing_submissions ADD COLUMN IF NOT EXISTS ai_corrected text;
ALTER TABLE writing_submissions
    DROP CONSTRAINT IF EXISTS writing_submissions_source_check;
ALTER TABLE writing_submissions
    ADD CONSTRAINT writing_submissions_source_check CHECK (source IN ('free', 'weekly', 'ai'));

-- Progreso por skill (UC-006).
CREATE TABLE IF NOT EXISTS skill_progress (
    user_id bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    skill   text NOT NULL CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos')),
    xp      integer NOT NULL DEFAULT 0,
    level   integer NOT NULL DEFAULT 1,
    PRIMARY KEY (user_id, skill)
);

ALTER TABLE skill_progress DROP CONSTRAINT IF EXISTS skill_progress_skill_check;
ALTER TABLE skill_progress
    ADD CONSTRAINT skill_progress_skill_check
    CHECK (skill IN ('conjugacion', 'casos', 'verbos', 'vocabulario', 'oraciones', 'genero', 'plural', 'prefijos', 'sufijos'));

-- Voces de Любава: textos y referencia al mp3 (el audio vive en el repo).
CREATE TABLE IF NOT EXISTS voice_lines (
    id          text PRIMARY KEY,
    categoria   text NOT NULL CHECK (categoria IN ('excellent', 'encouragement', 'welcome_back', 'normal', 'progress')),
    titulo      text NOT NULL,
    ru          text NOT NULL,
    es          text NOT NULL,
    audio_path  text NOT NULL,
    peso        numeric(4,3) NOT NULL DEFAULT 1.000,
    activo      boolean NOT NULL DEFAULT TRUE,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS voice_sends (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id  bigint NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    voice_id text NOT NULL REFERENCES voice_lines (id) ON UPDATE CASCADE,
    sent_at  timestamptz NOT NULL DEFAULT now()
);

-- Eventos de observabilidad de todos los UC.
CREATE TABLE IF NOT EXISTS events (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_type text NOT NULL,
    user_id    bigint REFERENCES users (id) ON DELETE CASCADE,
    payload    jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_cards_due ON cards (user_id, next_review_at);
CREATE INDEX IF NOT EXISTS idx_attempts_user_date ON exercise_attempts (user_id, answered_at);
CREATE INDEX IF NOT EXISTS idx_attempts_skill ON exercise_attempts (user_id, skill, is_correct);
CREATE INDEX IF NOT EXISTS idx_writing_user_date ON writing_submissions (user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_voice_sends_user_date ON voice_sends (user_id, sent_at);
CREATE INDEX IF NOT EXISTS idx_events_type_date ON events (event_type, created_at);
CREATE INDEX IF NOT EXISTS idx_exercises_set ON exercises (set_id, activo);
CREATE INDEX IF NOT EXISTS idx_exercises_filter ON exercises (skill, lang, activo);
CREATE INDEX IF NOT EXISTS idx_exercises_pool ON exercises (en_practica, lang, activo);

-- Tabla dedicada para /vocabulary: consulta de referencia, no ejercicio evaluable.
-- No usa SRS, mastería ni tope diario.
CREATE TABLE IF NOT EXISTS vocabulary_words (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    palabra     text NOT NULL,      -- palabra en cirílico (sin marcas de acento)
    pronunciacion text NOT NULL,    -- transliteración con acento en la vocal tónica
    tipo        text NOT NULL CHECK (tipo IN ('sustantivo', 'adjetivo', 'verbo')),
    genero      text CHECK (genero IN ('masculino', 'femenino', 'neutro')),  -- solo sustantivos
    traduccion  text NOT NULL,      -- significado en español
    nivel       text NOT NULL CHECK (nivel IN ('A1', 'A2', 'B1', 'B2')),
    activo      boolean NOT NULL DEFAULT TRUE,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_vocabulary_palabra_tipo
    ON vocabulary_words (palabra, tipo);
CREATE INDEX IF NOT EXISTS idx_vocabulary_activo
    ON vocabulary_words (activo) WHERE activo = TRUE;
CREATE INDEX IF NOT EXISTS idx_vocabulary_tipo_activo
    ON vocabulary_words (tipo, activo) WHERE activo = TRUE;
