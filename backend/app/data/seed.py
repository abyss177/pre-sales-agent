"""预置数据：账号 / 产品价格 / 活动 / 违禁词 / 知识库语料。可重复执行（幂等）。"""
import os

from sqlalchemy import select

from app.core import knowledge_base
from app.models.db_models import (
    BlockWord, KnowledgeDocument, PriceConfig, PromotionConfig, User, async_session,
)
from app.utils.auth import hash_password

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_MD = os.path.join(BASE_DIR, "products", "seed_products.md")


async def seed_users(db) -> None:
    if await db.scalar(select(User).where(User.username == "admin")):
        return
    users = [
        User(username="admin", password_hash=hash_password("admin123"), name="系统管理员", role="admin"),
        User(username="manager", password_hash=hash_password("manager123"), name="销售主管", role="manager"),
        User(username="sales1", password_hash=hash_password("sales123"), name="销售小李", role="sales"),
        User(username="qa1", password_hash=hash_password("qa123"), name="质检专员", role="qa"),
    ]
    db.add_all(users)
    await db.commit()


async def seed_products(db) -> None:
    if await db.scalar(select(PriceConfig).limit(1)):
        return
    products = [
        PriceConfig(product_code="basic", product_name="云销CRM 基础版", base_price=500),
        PriceConfig(product_code="ecommerce", product_name="云销CRM 电商版", base_price=800),
        PriceConfig(product_code="enterprise", product_name="云销CRM 企业版", base_price=1500),
    ]
    db.add_all(products)
    promo = PromotionConfig(
        name="新客户限时9折", product_code="ecommerce", discount_extra=0.9,
        gift_description="送3个月增值包",
    )
    db.add(promo)
    await db.commit()


async def seed_block_words(db) -> None:
    if await db.scalar(select(BlockWord).limit(1)):
        return
    words = [
        BlockWord(word="最好", category="absolute", severity="high"),
        BlockWord(word="唯一", category="absolute", severity="high"),
        BlockWord(word="绝对", category="absolute", severity="high"),
        BlockWord(word="100%", category="absolute", severity="high"),
        BlockWord(word="保证", category="promise", severity="high"),
        BlockWord(word="稳赚", category="promise", severity="high"),
        BlockWord(word="碾压", category="competitive", severity="medium"),
        BlockWord(word="吊打", category="competitive", severity="medium"),
    ]
    db.add_all(words)
    await db.commit()


async def seed_knowledge(db) -> None:
    """导入产品语料作为知识库文档（无文档时）。"""
    if await db.scalar(select(KnowledgeDocument).limit(1)):
        return
    if not os.path.exists(PRODUCTS_MD):
        return
    doc = KnowledgeDocument(name="云销产品手册", file_path=PRODUCTS_MD, file_type="md", status="pending")
    db.add(doc)
    await db.commit()
    await knowledge_base.process_document(db, doc.id)


async def seed_all() -> None:
    async with async_session() as db:
        await seed_users(db)
        await seed_products(db)
        await seed_block_words(db)
        await seed_knowledge(db)
