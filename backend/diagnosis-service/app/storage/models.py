"""Persistent investigation and execution records (SCRUM-31 storage step 2)."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint, DateTime, FetchedValue, ForeignKey, ForeignKeyConstraint, Index,
    Integer, String, Text, UniqueConstraint, Uuid, text,
)
from sqlalchemy.dialects.postgresql import JSONB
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
    jobs: Mapped[list["DiagnosisJob"]] = relationship(back_populates="diagnosis", passive_deletes="all")
    locked_spec: Mapped["LockedSpecRecord | None"] = relationship(
        back_populates="diagnosis", passive_deletes="all",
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
