"""initial_notes

Revision ID: dd74f0cb65fb
Revises: 
Create Date: 2026-10-19 16:22:48.343801

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
# 自动生成的当前版本号
revision: str = 'dd74f0cb65fb'
# 上一个版本编号
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# 描述升级操作
def upgrade() -> None:
    """Upgrade schema."""
      # 描述初始版本的 notes 表，供空数据库创建这张表
    op.create_table(
        "notes",

        # 主键编号，由 PostgreSQL 自动生成
        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),

        # nullable=False：这一列不允许保存 NULL
        sa.Column(
            "title",
            sa.String(length=100),
            nullable=False,
            comment="标题",
        ),
        sa.Column(
            "content",
            sa.Text(),
            nullable=False,
            comment="内容",
        ),
        sa.Column(
            "create_at",
            sa.DateTime(),
            nullable=False,
            comment="创建时间",
        ),

        # 旧笔记可以没有更新时间，因此允许 NULL
        sa.Column(
            "update_at",
            sa.DateTime(),
            nullable=True,
            comment="更新时间",
        ),
    )

# 描述撤销操作
def downgrade() -> None:
    """Downgrade schema."""
    # 撤销最初的建表操作：删除整张表，也会删除其中的数据
    op.drop_table("notes")
