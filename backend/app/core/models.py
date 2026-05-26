"""Import all ORM models so SQLAlchemy can resolve string relationships."""

from app.logs import models as logs_models  # noqa: F401
from app.settings import models as settings_models  # noqa: F401
from app.signals import models as signals_models  # noqa: F401
from app.telegram import models as telegram_models  # noqa: F401
from app.trades import models as trades_models  # noqa: F401
from app.trading_accounts import models as trading_account_models  # noqa: F401
from app.users import models as users_models  # noqa: F401
