from app.models.system_setting import SystemSetting


class SettingsRepository:

    async def get_settings(self) -> SystemSetting | None:
        return await SystemSetting.find_one()

    async def create_settings(self, setting: SystemSetting) -> SystemSetting:
        return await setting.insert()

    async def update_settings(self, setting: SystemSetting) -> SystemSetting:
        return await setting.save()


settings_repository = SettingsRepository()
