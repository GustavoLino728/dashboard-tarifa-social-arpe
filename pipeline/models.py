from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import (
    String, Integer, SmallInteger, Boolean, Date, DateTime, Numeric,
    BigInteger, Text, ForeignKey, UniqueConstraint, CheckConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Uf(Base):
    __tablename__ = "uf"
    sigla: Mapped[str] = mapped_column(String(2), primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False)


class Concessionaria(Base):
    __tablename__ = "concessionaria"
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    uf: Mapped[str] = mapped_column(String(2), ForeignKey("uf.sigla"), nullable=False)
    servico: Mapped[str] = mapped_column(String(20), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False, default="distribuicao")
    __table_args__ = (
        UniqueConstraint("nome", "uf", "servico", name="uq_concessionaria"),
        CheckConstraint("servico IN ('agua','energia')", name="ck_conc_servico"),
    )


class Municipio(Base):
    __tablename__ = "municipio"
    codigo_ibge: Mapped[str] = mapped_column(String(7), primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    nome_normalizado: Mapped[str] = mapped_column(String(120), nullable=False)
    uf: Mapped[str] = mapped_column(String(2), ForeignKey("uf.sigla"), nullable=False)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    concessionaria_agua_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("concessionaria.id"), nullable=True
    )
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    __table_args__ = (
        UniqueConstraint("uf", "nome_normalizado", name="uq_municipio_uf_norm"),
    )


class PerfilImovel(Base):
    __tablename__ = "perfil_imovel"
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    descricao: Mapped[str | None] = mapped_column(String(200))
    servico: Mapped[str] = mapped_column(String(20), nullable=False, default="agua")


class Competencia(Base):
    __tablename__ = "competencia"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ano: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    mes: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    data_ref: Mapped[date] = mapped_column(Date, nullable=False)
    __table_args__ = (
        UniqueConstraint("ano", "mes", name="uq_competencia_ano_mes"),
    )


class FatoCadastramento(Base):
    __tablename__ = "fato_cadastramento"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencia.id"), nullable=False)
    municipio_codigo_ibge: Mapped[str] = mapped_column(
        ForeignKey("municipio.codigo_ibge"), nullable=False
    )
    concessionaria_id: Mapped[int] = mapped_column(
        ForeignKey("concessionaria.id"), nullable=False
    )
    servico: Mapped[str] = mapped_column(String(20), nullable=False, default="agua")
    economias_residenciais_ativas: Mapped[int] = mapped_column(Integer, nullable=False)
    economias_beneficiadas_tspe: Mapped[int] = mapped_column(Integer, nullable=False)
    status_qualidade: Mapped[str] = mapped_column(String(12), nullable=False, default="validado")
    fonte_arquivo: Mapped[str] = mapped_column(String(255), nullable=False)
    fonte_aba: Mapped[str | None] = mapped_column(String(80))
    fonte_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    carregado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    __table_args__ = (
        UniqueConstraint(
            "competencia_id", "municipio_codigo_ibge", "servico", "concessionaria_id",
            name="uq_cad_chave",
        ),
        CheckConstraint(
            "economias_beneficiadas_tspe <= economias_residenciais_ativas",
            name="ck_cad_benef_le_ativas",
        ),
    )


class FatoFaturamento(Base):
    __tablename__ = "fato_faturamento"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    competencia_id: Mapped[int] = mapped_column(ForeignKey("competencia.id"), nullable=False)
    municipio_codigo_ibge: Mapped[str] = mapped_column(
        ForeignKey("municipio.codigo_ibge"), nullable=False
    )
    perfil_imovel_id: Mapped[int] = mapped_column(
        ForeignKey("perfil_imovel.id"), nullable=False
    )
    concessionaria_id: Mapped[int] = mapped_column(
        ForeignKey("concessionaria.id"), nullable=False
    )
    servico: Mapped[str] = mapped_column(String(20), nullable=False, default="agua")
    valor_faturado: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status_qualidade: Mapped[str] = mapped_column(String(12), nullable=False, default="validado")
    fonte_arquivo: Mapped[str] = mapped_column(String(255), nullable=False)
    fonte_aba: Mapped[str | None] = mapped_column(String(80))
    fonte_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    carregado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    __table_args__ = (
        UniqueConstraint(
            "competencia_id", "municipio_codigo_ibge", "perfil_imovel_id",
            "servico", "concessionaria_id",
            name="uq_fat_chave",
        ),
    )


class LogIngestao(Base):
    __tablename__ = "log_ingestao"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tipo_fato: Mapped[str] = mapped_column(String(20), nullable=False)
    fonte_arquivo: Mapped[str] = mapped_column(String(255), nullable=False)
    descricao: Mapped[str | None] = mapped_column(String(255))
    fonte_aba: Mapped[str | None] = mapped_column(String(80))
    fonte_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    competencia_id: Mapped[int | None] = mapped_column(ForeignKey("competencia.id"))
    linhas_lidas: Mapped[int] = mapped_column(Integer, nullable=False)
    linhas_carregadas: Mapped[int] = mapped_column(Integer, nullable=False)
    linhas_rejeitadas: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    mensagem_erro: Mapped[str | None] = mapped_column(Text)
    iniciado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    finalizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))