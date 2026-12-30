-- StudyMind AI - MySQL 8+ Database Schema (BCS515B)
-- Strictly no local LLMs; stores structured study data, datasets, ML/DL checkpoints, predictions, and Gemini outputs.

CREATE DATABASE IF NOT EXISTS studymind_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE studymind_ai;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'student',
    allow_external_ai BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notebooks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    subject VARCHAR(150) NOT NULL DEFAULT 'General',
    description TEXT,
    source_capacity INT NOT NULL DEFAULT 1250,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    filename VARCHAR(255) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(500),
    source_url VARCHAR(1000),
    file_size BIGINT NOT NULL DEFAULT 0,
    content_hash VARCHAR(64) NOT NULL,
    subject VARCHAR(150),
    unit VARCHAR(100),
    chapter VARCHAR(150),
    topic VARCHAR(200),
    doc_category VARCHAR(50) NOT NULL DEFAULT 'notes', -- notes, syllabus, question_paper, textbook, research_paper, webpage
    exam_year INT NULL,
    ocr_used BOOLEAN NOT NULL DEFAULT FALSE,
    is_duplicate BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(50) NOT NULL DEFAULT 'ready', -- processing, ready, error, duplicate
    error_message TEXT,
    extracted_text LONGTEXT,
    chunk_count INT NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_doc_notebook (notebook_id),
    INDEX idx_doc_hash (content_hash),
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    notebook_id INT NOT NULL,
    chunk_index INT NOT NULL,
    content LONGTEXT NOT NULL,
    subject VARCHAR(150),
    unit VARCHAR(100),
    topic VARCHAR(200),
    token_estimate INT NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_chunk_notebook (notebook_id),
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS datasets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    origin_type VARCHAR(50) NOT NULL DEFAULT 'real', -- real, synthetic, mixed
    record_count INT NOT NULL DEFAULT 0,
    validated_count INT NOT NULL DEFAULT 0,
    version INT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dataset_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id INT NOT NULL,
    notebook_id INT NOT NULL,
    subject VARCHAR(150),
    unit VARCHAR(100),
    topic VARCHAR(200),
    question TEXT NOT NULL,
    answer LONGTEXT,
    marks INT NOT NULL DEFAULT 5,
    exam_year INT NULL,
    frequency INT NOT NULL DEFAULT 1,
    difficulty VARCHAR(30) NOT NULL DEFAULT 'medium',
    source_ref VARCHAR(300),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_validated BOOLEAN NOT NULL DEFAULT TRUE,
    record_hash VARCHAR(64),
    label_important INT NULL, -- 1 if historically repeated/important, 0 otherwise
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_dsrec_dataset (dataset_id),
    INDEX idx_dsrec_hash (record_hash),
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS question_papers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    document_id INT NULL,
    title VARCHAR(255) NOT NULL,
    subject VARCHAR(150),
    exam_year INT NOT NULL,
    total_marks INT NOT NULL DEFAULT 100,
    is_actual_target BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS extracted_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper_id INT NOT NULL,
    notebook_id INT NOT NULL,
    question_text TEXT NOT NULL,
    marks INT NOT NULL DEFAULT 5,
    unit VARCHAR(100),
    topic VARCHAR(200),
    difficulty VARCHAR(30) NOT NULL DEFAULT 'medium',
    exam_year INT NULL,
    question_hash VARCHAR(64),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paper_id) REFERENCES question_papers(id) ON DELETE CASCADE,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS generated_answers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'assistant', -- user, assistant
    query_text TEXT,
    answer_text LONGTEXT NOT NULL,
    citations_json LONGTEXT,
    mode_used VARCHAR(30) NOT NULL DEFAULT 'offline',
    model_used VARCHAR(100),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    unit VARCHAR(100),
    note_type VARCHAR(50) NOT NULL DEFAULT 'short', -- short, detailed, study_plan, saved_answer
    content LONGTEXT NOT NULL,
    mode_used VARCHAR(30) NOT NULL DEFAULT 'offline',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    prompt TEXT,
    file_path VARCHAR(500) NOT NULL,
    mime_type VARCHAR(100) NOT NULL DEFAULT 'image/png',
    mode_used VARCHAR(30) NOT NULL DEFAULT 'online',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mind_maps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    map_type VARCHAR(50) NOT NULL DEFAULT 'mindmap', -- mindmap, flowchart
    graph_json LONGTEXT NOT NULL,
    mode_used VARCHAR(30) NOT NULL DEFAULT 'offline',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quizzes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    quiz_type VARCHAR(50) NOT NULL DEFAULT 'mcq', -- mcq, descriptive, flashcards
    questions_json LONGTEXT NOT NULL,
    mode_used VARCHAR(30) NOT NULL DEFAULT 'offline',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS test_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    quiz_id INT NOT NULL,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    score FLOAT NOT NULL DEFAULT 0,
    max_score FLOAT NOT NULL DEFAULT 0,
    percentage FLOAT NOT NULL DEFAULT 0,
    answers_json LONGTEXT,
    feedback_json LONGTEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS model_versions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    algorithm VARCHAR(100) NOT NULL, -- logistic_regression, random_forest, xgboost, sklearn_mlp, pytorch_ann
    version INT NOT NULL DEFAULT 1,
    artifact_path VARCHAR(500) NOT NULL,
    train_year_max INT NULL,
    val_accuracy FLOAT NOT NULL DEFAULT 0,
    val_precision FLOAT NOT NULL DEFAULT 0,
    val_recall FLOAT NOT NULL DEFAULT 0,
    val_f1 FLOAT NOT NULL DEFAULT 0,
    test_accuracy FLOAT NOT NULL DEFAULT 0,
    test_f1 FLOAT NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    history_json LONGTEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS training_jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    dataset_id INT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'completed', -- running, completed, failed
    best_model_name VARCHAR(100),
    best_f1 FLOAT NOT NULL DEFAULT 0,
    split_summary_json LONGTEXT,
    metrics_json LONGTEXT,
    error_message TEXT,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at DATETIME NULL,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    model_version_id INT NULL,
    target_year INT NULL,
    top_k INT NOT NULL DEFAULT 20,
    title VARCHAR(255) NOT NULL,
    predicted_items_json LONGTEXT NOT NULL,
    model_paper_json LONGTEXT,
    analytics_json LONGTEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (model_version_id) REFERENCES model_versions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS prediction_evaluations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    prediction_id INT NOT NULL,
    actual_paper_id INT NOT NULL,
    notebook_id INT NOT NULL,
    precision_at_k FLOAT NOT NULL DEFAULT 0,
    recall_at_k FLOAT NOT NULL DEFAULT 0,
    f1_score FLOAT NOT NULL DEFAULT 0,
    marks_weighted_coverage FLOAT NOT NULL DEFAULT 0,
    correct_matches_json LONGTEXT,
    missed_questions_json LONGTEXT,
    incorrect_predictions_json LONGTEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE CASCADE,
    FOREIGN KEY (actual_paper_id) REFERENCES question_papers(id) ON DELETE CASCADE,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS research_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    notebook_id INT NOT NULL,
    user_id INT NOT NULL,
    query_text TEXT NOT NULL,
    summary_text LONGTEXT NOT NULL,
    sources_json LONGTEXT,
    mode_used VARCHAR(30) NOT NULL DEFAULT 'online',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (notebook_id) REFERENCES notebooks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
