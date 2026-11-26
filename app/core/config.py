from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    """ 集中定义应用配置及其默认值 """
    app_name:str = "第十六章 项目结构与工程化"

    debug:bool = False
    model_config=SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra = "ignore"
    )


# 创建配置对象，供其它模块使用
settings = Settings()
