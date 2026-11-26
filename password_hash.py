"""
第九章密码工具复习
    生成：UTF-8 密码 + 随机盐 → PBKDF2-HMAC-SHA256 → Base64 → 四段字符串。
    校验：严格拆分/解码 → 用原盐和原轮数重算 → compare_digest。
    ASCII 解码的是 Base64 文本，不是中文密码；Base64 不负责加密。
    新生成记录固定为 16 字节盐、32 字节结果、600000 轮。
    本例只生成新 PBKDF2，允许验证历史 bcrypt 和 bcrypt_sha256。
    旧格式验证成功不会自动更新数据库；真实依赖故障不伪装成普通密码错误。
    MAX_PBKDF2_ROUNDS 是本项目解析记录的成本上限，不是普适推荐值。
    1024 字节密码上限同样是本练习的资源约束，创建与校验采用相同规则。
    此模块只提供同步函数；异步 HTTP 接口用 run_in_threadpool 执行校验。
    python -X utf8 password_hash.py：仅运行原来的独立生成/正确与错误密码实验。
    更多问答见 9.py 顶部；旧 bcrypt 依赖版本与本机已验证组合保持一致。
"""

import base64
import hashlib
import hmac
import os

from passlib.context import CryptContext
# Base64 是一种编码方式，可以把任意字节转换为便于保存、传输的文本。
# base64编码的特点是：编码后的文本只包含字母、数字和少量符号（A-Z  a-z  0-9  +  / 以及填充符 =（）），便于在各种环境中使用。

# 配置参数
PBKDF2_ROUNDS = 600_000  # PBKDF2算法的迭代次数，增加哈希计算的复杂度 
MAX_PBKDF2_ROUNDS = 2_000_000
MAX_PASSWORD_BYTES = 1024
MAX_HASH_RECORD_LENGTH = 1024

# 只用于历史记录校验；本模块的新记录由下方 PBKDF2 函数生成。
pwd_context = CryptContext(schemes=["bcrypt_sha256", "bcrypt"], deprecated="auto")


"""
密码 + 盐 + 迭代次数
        ↓
     PBKDF2
        ↓
一段固定长度的字节结果

"""

def hash_password(password: str) -> str:
    """
    对密码进行哈希处理,返回哈希后的密码字符串

    """
    if not isinstance(password, str) or not password:
        raise ValueError("密码不能为空")
    if len(password) < 6:
        raise ValueError("密码长度不能小于6位")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("密码的 UTF-8 字节数不能超过 1024")
    # 生成随机盐值----16个字节
    salt = os.urandom(16) 
    # 使用密码、随机盐和迭代次数进行哈希处理
    hashed = hashlib.pbkdf2_hmac(
        'sha256',  # 使用SHA-256哈希算法
        password.encode('utf-8'),  # 将密码编码为字节
        salt,  # 使用随机盐
        PBKDF2_ROUNDS,  # 设置迭代次数
        dklen=32,  # 设置输出的哈希长度为32字节
    )
    # 上面两步，已经得到了一个32字节的哈希结果和一个16字节的盐值
    # 将盐和哈希结果进行base64编码成文本，便于存储和传输
    salt_b64 = base64.b64encode(salt).decode('ascii')
    hashed_b64 = base64.b64encode(hashed).decode('ascii')

    # 返回最后的密码格式：pbkdf2_sha256$迭代次数$盐的文本$结果的文本
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt_b64}${hashed_b64}" 

def verify_password(plain_pwd: str, hashed_pwd: str) -> bool:
    """
    验证密码是否匹配哈希后的密码
    """
    if not isinstance(plain_pwd, str) or not isinstance(hashed_pwd, str):
        return False
    if not plain_pwd or not hashed_pwd or len(hashed_pwd) > MAX_HASH_RECORD_LENGTH:
        return False

    try:
        password_bytes = plain_pwd.encode("utf-8")
        if len(password_bytes) > MAX_PASSWORD_BYTES:
            return False

        if hashed_pwd.startswith("pbkdf2_sha256$"):
            # 分解哈希后的密码字符串，获取算法、迭代次数、盐和哈希结果
            # pbkdf2_sha256$迭代次数$盐的文本$结果的文本
            _, rounds, salt_b64, hashed_b64 = hashed_pwd.split("$")
            rounds = int(rounds)
            if not 0 < rounds <= MAX_PBKDF2_ROUNDS:
                return False

            # 解码
            salt = base64.b64decode(salt_b64, validate=True)
            hashed = base64.b64decode(hashed_b64, validate=True)
            # 固定长度是本项目自定义格式的约定，不是 PBKDF2 算法的普遍限制。
            if len(salt) != 16 or len(hashed) != 32:
                return False

            # 使用相同的盐和迭代次数对输入的密码进行哈希处理
            # PBKDF2的特点：所有输入相同，那么计算结果就相同
            expected = hashlib.pbkdf2_hmac(
                "sha256", password_bytes, salt, rounds, dklen=32
            )
            # 使用适合比较密码哈希的函数，减少比较耗时泄露内容信息的风险
            return hmac.compare_digest(expected, hashed)

        if hashed_pwd.startswith(("$2a$", "$2b$", "$2y$", "$bcrypt-sha256$")):
            # 使用bcrypt算法验证密码
            # 共享管理器包含 bcrypt 与 bcrypt_sha256；正确前缀为 $bcrypt-sha256$。
            return pwd_context.verify(plain_pwd, hashed_pwd)
        return False
    except (ValueError, TypeError, UnicodeError, OverflowError):
        # 损坏/不支持的记录返回 False；不使用 except Exception 掩盖依赖或编程故障。
        return False



""" 密码哈希总结
所用哈希算法，随机盐值，迭代次数，哈希长度，都是为了增加密码哈希的安全性。
四种参数缺一不可
同时在取用哈希后的密码时，必须使用相同的算法、盐值和迭代次数才能验证成功。

"""
if __name__ == "__main__":
    # 测试密码哈希和验证
    plain_pwd = "123456"
    hashed_pwd = hash_password(plain_pwd)
    print(f"密码哈希后的字符串: {hashed_pwd}")

    # 验证密码
    is_valid = verify_password(plain_pwd, hashed_pwd)
    print(f"Password is valid: {is_valid}")

    # 验证错误密码
    is_valid_wrong = verify_password("wrong_password", hashed_pwd)
    print(f"Wrong password is valid: {is_valid_wrong}")
