"""Persistent investigation and execution records (SCRUM-31 storage step 2)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, FetchedValue, ForeignKey, ForeignKeyConstraint, Index,
    Integer, Numeric, String, Text, UniqueConstraint, Uuid, text,
)
from sqlalchemy.dialects.postgresql import BYTEA, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Diagnosis(Base):
    __tablename__ = "diagnoses"
    __table_args__ = (
        UniqueConstraint("id", "project_id", name="uq_diagnoses_id_project"),
        CheckConstraint(
            "status IN ('SPEC_DRAFT','SPEC_LOCKED','RUNNING','COMPLETED','FAILED')",
            name="ck_diagnoses_status",
        ),
        CheckConstraint("(status = 'COMPLETED') = (completed_at IS NOT NULL)", name="ck_diagnoses_completion"),
        CheckConstraint("jsonb_typeof(request_payload) = 'object'", name="ck_diagnoses_request_object"),
        CheckConstraint("jsonb_typeof(analysis_context) = 'object'", name="ck_diagnoses_context_object"),
        CheckConstraint("jsonb_typeof(draft_spec_payload) = 'object'", name="ck_diagnoses_draft_object"),
        Index("ix_diagnoses_owner_project_created", "owner_id", "project_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(Uuid)
    owner_id: Mapped[UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(20), server_default="SPEC_DRAFT")
    request_payload: Mapped[dict] = mapped_column(JSONB)
    analysis_context: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    draft_spec_payload: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("clock_timestamp()"), server_onupdate=FetchedValue(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped["DiagnosisResultRecord | None"] = relationship(
        back_populates="diagnosis", passive_deletes="all",
    )
    jobs: Mapped[list["DiagnosisJob"]] = relationship(back_populates="diagnosis", passive_deletes="all")
    locked_spec: Mapped["LockedSpecRecord | None"] = relationship(
        back_populates="diagnosis", passive_deletes="all",
    )
    recommendations: Mapped[list["RecommendationRecord"]] = relationship(
        back_populates="diagnosis", passive_deletes="all", order_by="RecommendationRecord.rank",
    )
    variants: Mapped[list["VariantRecord"]] = relationship(
        back_populates="diagnosis", passive_deletes="all", order_by="VariantRecord.variant_id",
    )


class DiagnosisJob(Base):
    __tablename__ = "diagnosis_jobs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["diagnosis_id", "project_id"], ["diagnoses.id", "diagnoses.project_id"],
            name="fk_jobs_diagnosis_project", ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('QUEUED','RUNNING','RETRYING','COMPLETED','FAILED')", name="ck_jobs_status",
        ),
        CheckConstraint("attempt_count >= 0 AND retry_limit >= 0", name="ck_jobs_nonnegative_counts"),
        CheckConstraint("attempt_count::bigint <= retry_limit::bigint + 1", name="ck_jobs_attempt_budget"),
        CheckConstraint(
            "(status IN ('COMPLETED','FAILED')) = (completed_at IS NOT NULL)", name="ck_jobs_completion",
        ),
        CheckConstraint("(status = 'RETRYING') = (next_retry_at IS NOT NULL)", name="ck_jobs_retry_time"),
        Index(
            "uq_jobs_one_active_per_diagnosis", "diagnosis_id", unique=True,
            postgresql_where=text("status IN ('QUEUED','RUNNING','RETRYING')"),
        ),
        Index("ix_jobs_status_next_retry", "status", "next_retry_at"),
        Index("ix_jobs_diagnosis_id", "diagnosis_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    diagnosis_id: Mapped[UUID] = mapped_column(Uuid)
    project_id: Mapped[UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(20), server_default="QUEUED")
    attempt_count: Mapped[int] = mapped_column(Integer, server_default="0")
    retry_limit: Mapped[int] = mapped_column(Integer)
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    diagnosis: Mapped[Diagnosis] = relationship(back_populates="jobs")


class LockedSpecRecord(Base):
    """One confirmed spec per diagnosis; database migration prevents updates."""

    __tablename__ = "locked_specs"
    __table_args__ = (
        CheckConstraint("jsonb_typeof(spec_payload) = 'object'", name="ck_locked_specs_payload_object"),
        CheckConstraint("spec_hash ~ '^sha256:[0-9a-f]{64}$'", name="ck_locked_specs_hash_format"),
        Index("ix_locked_specs_hash", "spec_hash"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_locked_specs_diagnosis", ondelete="RESTRICT"),
        primary_key=True,
    )
    spec_payload: Mapped[dict] = mapped_column(JSONB)
    spec_hash: Mapped[str] = mapped_column(String(71))
    locked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    diagnosis: Mapped[Diagnosis] = relationship(back_populates="locked_spec")


class RecommendationRecord(Base):
    """A ranked finding plus indexed history fields matching its full payload."""

    __tablename__ = "recommendations"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"],
                             name="fk_recommendations_locked_spec", ondelete="RESTRICT"),
        CheckConstraint("rank BETWEEN 1 AND 5", name="ck_recommendations_rank"),
        CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_recommendations_payload_object"),
        CheckConstraint("payload ? 'rank' AND payload->'rank' = to_jsonb(rank)", name="ck_recommendations_payload_rank"),
        CheckConstraint(
            "(payload #> '{bottleneck,type}') IS NOT NULL AND "
            "payload #> '{bottleneck,type}' = to_jsonb(bottleneck_type)",
            name="ck_recommendations_payload_type",
        ),
        CheckConstraint(
            "(payload #>> '{bottleneck,componentId}') IS NOT NULL AND "
            "lower(payload #>> '{bottleneck,componentId}') = component_id::text",
            name="ck_recommendations_payload_component",
        ),
        CheckConstraint(
            "bottleneck_type IN ('database','cpu','memory','network','diskIo','concurrency','externalDependency','other')",
            name="ck_recommendations_bottleneck_type",
        ),
        Index("ix_recommendations_bottleneck", "bottleneck_type", "component_id"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_recommendations_diagnosis", ondelete="RESTRICT"),
        primary_key=True,
    )
    rank: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    bottleneck_type: Mapped[str] = mapped_column(String(30))
    component_id: Mapped[UUID] = mapped_column(Uuid)
    diagnosis: Mapped[Diagnosis] = relationship(back_populates="recommendations")


class DiagnosisFindingRecord(Base):
    """A deterministic finding saved while the code was still available.

    `position` is the finding's place in the detected order and identifies it within the diagnosis. `key` is what a
    recommendation cites and is not unique: the same table name in two database components gives two findings.
    """

    __tablename__ = "diagnosis_findings"
    __table_args__ = (
        CheckConstraint("kind IN ('unindexedForeignKey','missingPrimaryKey','queryInLoop')",
                        name="ck_diagnosis_findings_kind"),
        CheckConstraint("position >= 0", name="ck_diagnosis_findings_position"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_diagnosis_findings_diagnosis", ondelete="RESTRICT"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    key: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(30))
    component_id: Mapped[str | None] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text)


class VariantRecord(Base):
    """One experiment choice; recommendation membership is stored in link rows."""

    __tablename__ = "variants"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"],
                            name="fk_variants_locked_spec", ondelete="RESTRICT"),
        CheckConstraint("variant_id IN ('baseline','sandboxA','sandboxB','solo')", name="ck_variants_id"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_variants_diagnosis", ondelete="RESTRICT"), primary_key=True,
    )
    variant_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    diagnosis: Mapped[Diagnosis] = relationship(back_populates="variants")
    recommendation_links: Mapped[list["VariantRecommendationRecord"]] = relationship(
        back_populates="variant", passive_deletes="all", order_by="VariantRecommendationRecord.rank",
    )
    benchmark_runs: Mapped[list["BenchmarkRunRecord"]] = relationship(
        back_populates="variant", passive_deletes="all", order_by="BenchmarkRunRecord.run_number",
    )


# `files` may hold only counts and paths: an array of at most 50 entries, each with exactly these four keys.
CODE_CHANGE_KEYS_ONLY = (
    "NOT jsonb_path_exists(files, "
    "'$[*].keyvalue() ? (@.key != \"path\" && @.key != \"edits\" && @.key != \"linesAdded\" && @.key != \"linesRemoved\")')"
)
CODE_CHANGE_KEYS_PRESENT = (
    "NOT jsonb_path_exists(files, "
    "'$[*] ? (!(exists(@.path) && exists(@.edits) && exists(@.linesAdded) && exists(@.linesRemoved)))')"
)
CODE_CHANGE_TYPES = (
    "NOT jsonb_path_exists(files, "
    "'$[*] ? (@.path.type() != \"string\" || @.edits.type() != \"number\" || "
    "@.linesAdded.type() != \"number\" || @.linesRemoved.type() != \"number\")')"
)


class VariantCodeChangeRecord(Base):
    """What one recommendation changed in one variant's build: per file, edit and line counts. Never code."""

    __tablename__ = "variant_code_changes"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"],
                             name="fk_variant_code_changes_variant", ondelete="RESTRICT"),
        CheckConstraint("rank BETWEEN 1 AND 5", name="ck_variant_code_changes_rank"),
        CheckConstraint("jsonb_typeof(files) = 'array'", name="ck_variant_code_changes_files_array"),
        CheckConstraint("CASE WHEN jsonb_typeof(files) = 'array' THEN jsonb_array_length(files) <= 50 ELSE FALSE END",
                        name="ck_variant_code_changes_files_max"),
        CheckConstraint(CODE_CHANGE_KEYS_ONLY, name="ck_variant_code_changes_keys_only"),
        CheckConstraint(CODE_CHANGE_KEYS_PRESENT, name="ck_variant_code_changes_keys_present"),
        CheckConstraint(CODE_CHANGE_TYPES, name="ck_variant_code_changes_types"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    variant_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    rank: Mapped[int] = mapped_column(Integer, primary_key=True)
    rebased: Mapped[bool] = mapped_column(Boolean)
    files: Mapped[list] = mapped_column(JSONB)


class VariantRecommendationRecord(Base):
    """A rank belongs to at most one variant within its own diagnosis."""

    __tablename__ = "variant_recommendations"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"],
                            name="fk_variant_links_variant", ondelete="RESTRICT"),
        ForeignKeyConstraint(["diagnosis_id", "rank"], ["recommendations.diagnosis_id", "recommendations.rank"],
                            name="fk_variant_links_recommendation", ondelete="RESTRICT"),
        CheckConstraint("rank BETWEEN 1 AND 5", name="ck_variant_links_rank"),
        CheckConstraint("variant_id <> 'baseline'", name="ck_variant_links_no_baseline"),
        Index("ix_variant_links_variant", "diagnosis_id", "variant_id"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    rank: Mapped[int] = mapped_column(Integer, primary_key=True)
    variant_id: Mapped[str] = mapped_column(String(20))
    variant: Mapped[VariantRecord] = relationship(back_populates="recommendation_links")


class BenchmarkRunRecord(Base):
    """One measured or errored run; computed summaries belong in final results."""

    __tablename__ = "benchmark_runs"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id", "variant_id"], ["variants.diagnosis_id", "variants.variant_id"],
                            name="fk_benchmark_runs_variant", ondelete="RESTRICT"),
        UniqueConstraint("diagnosis_id", "variant_id", "run_number", "outcome", name="uq_benchmark_runs_outcome"),
        CheckConstraint("run_number BETWEEN 1 AND 5", name="ck_benchmark_runs_number"),
        CheckConstraint("seed >= 0 AND seed = trunc(seed) AND seed < 'Infinity'::numeric", name="ck_benchmark_runs_seed"),
        CheckConstraint("source IN ('simulated','sandbox')", name="ck_benchmark_runs_source"),
        CheckConstraint("outcome IN ('ok','errored')", name="ck_benchmark_runs_outcome"),
        CheckConstraint("finished_at >= started_at", name="ck_benchmark_runs_time_order"),
        CheckConstraint(
            "CASE WHEN outcome = 'ok' THEN error_message IS NULL AND correctness IS NOT NULL AND "
            "CASE WHEN jsonb_typeof(correctness) = 'array' THEN jsonb_array_length(correctness) > 0 ELSE FALSE END "
            "ELSE correctness IS NULL AND error_message IS NOT NULL AND length(error_message) BETWEEN 1 AND 2000 END",
            name="ck_benchmark_runs_evidence",
        ),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    variant_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    run_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    seed: Mapped[Decimal] = mapped_column(Numeric)
    source: Mapped[str] = mapped_column(String(20))
    outcome: Mapped[str] = mapped_column(String(10))
    error_message: Mapped[str | None] = mapped_column(Text)
    correctness: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    variant: Mapped[VariantRecord] = relationship(back_populates="benchmark_runs")
    metrics: Mapped[list["BenchmarkMetricRecord"]] = relationship(
        back_populates="run", passive_deletes="all", order_by="BenchmarkMetricRecord.metric_name",
    )


class BenchmarkMetricRecord(Base):
    """One finite measurement, linked only to a run with outcome ok."""

    __tablename__ = "benchmark_metrics"
    __table_args__ = (
        ForeignKeyConstraint(
            ["diagnosis_id", "variant_id", "run_number", "run_outcome"],
            ["benchmark_runs.diagnosis_id", "benchmark_runs.variant_id", "benchmark_runs.run_number", "benchmark_runs.outcome"],
            name="fk_benchmark_metrics_ok_run", ondelete="RESTRICT",
        ),
        CheckConstraint("run_outcome = 'ok'", name="ck_benchmark_metrics_ok_run"),
        CheckConstraint("metric_name IN ('latencyP50','latencyP95','latencyP99','throughput','errorRate')", name="ck_benchmark_metrics_name"),
        CheckConstraint("value >= 0 AND value < 'Infinity'::numeric", name="ck_benchmark_metrics_finite_value"),
        CheckConstraint("metric_name <> 'errorRate' OR value <= 1", name="ck_benchmark_metrics_error_rate"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    variant_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    run_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    metric_name: Mapped[str] = mapped_column(String(20), primary_key=True)
    run_outcome: Mapped[str] = mapped_column(String(10), server_default="ok")
    value: Mapped[Decimal] = mapped_column(Numeric)
    run: Mapped[BenchmarkRunRecord] = relationship(back_populates="metrics")


class DiagnosisResultRecord(Base):
    """One immutable final contract document per diagnosis."""

    __tablename__ = "diagnosis_results"
    __table_args__ = (
        ForeignKeyConstraint(["diagnosis_id"], ["locked_specs.diagnosis_id"],
                             name="fk_results_locked_spec", ondelete="RESTRICT"),
        CheckConstraint("spec_hash ~ '^sha256:[0-9a-f]{64}$'", name="ck_results_hash_format"),
        CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_results_payload_object"),
        CheckConstraint("payload ? 'specHash' AND payload->>'specHash' = spec_hash", name="ck_results_payload_hash"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_results_diagnosis", ondelete="RESTRICT"), primary_key=True,
    )
    spec_hash: Mapped[str] = mapped_column(String(71))
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
    diagnosis: Mapped[Diagnosis] = relationship(back_populates="result")


class DiagnosisSourceRecord(Base):
    """The commit of the user's repository a diagnosis was benchmarked on, as the Repository Integration Service
    named it. One row per diagnosis; the commit is null when it did not say."""

    __tablename__ = "diagnosis_sources"
    __table_args__ = (
        CheckConstraint("commit_sha IS NULL OR commit_sha ~ '^[0-9a-f]{40}$'", name="ck_sources_commit_sha"),
        CheckConstraint("provider IS NULL OR provider IN ('github', 'bitbucket')", name="ck_sources_provider"),
    )

    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_sources_diagnosis", ondelete="CASCADE"), primary_key=True,
    )
    commit_sha: Mapped[str | None] = mapped_column(String(40))
    ref: Mapped[str | None] = mapped_column(String(255))
    provider: Mapped[str | None] = mapped_column(String(20))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))


class SandboxExecutionRecord(Base):
    """One variant's sandbox run: the hash of the token its harness reports with, and what it reported.

    PENDING until the harness reports (REPORTED, with its runs) or the runner gives up on it (FAILED or
    TIMED_OUT, with a reason). Only the token's SHA-256 is stored, never the token.
    """

    __tablename__ = "sandbox_executions"
    __table_args__ = (
        CheckConstraint("variant_id IN ('baseline','sandboxA','sandboxB','solo')", name="ck_sandbox_executions_variant"),
        CheckConstraint("status IN ('PENDING','REPORTED','FAILED','TIMED_OUT')", name="ck_sandbox_executions_status"),
        CheckConstraint("octet_length(token_sha256) = 32", name="ck_sandbox_executions_token"),
        CheckConstraint(
            "CASE status WHEN 'PENDING' THEN results IS NULL AND error IS NULL "
            "WHEN 'REPORTED' THEN COALESCE(jsonb_typeof(results) = 'array', FALSE) AND error IS NULL "
            "ELSE results IS NULL AND error IS NOT NULL AND length(error) BETWEEN 1 AND 2000 END",
            name="ck_sandbox_executions_outcome",
        ),
        Index("ix_sandbox_executions_diagnosis", "diagnosis_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    diagnosis_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("diagnoses.id", name="fk_sandbox_executions_diagnosis", ondelete="RESTRICT"),
    )
    variant_id: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default="PENDING")
    token_sha256: Mapped[bytes] = mapped_column(BYTEA)
    results: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    error: Mapped[str | None] = mapped_column(Text)
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
    worker_id: Mapped[str | None] = mapped_column(String(255))
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("clock_timestamp()"))
