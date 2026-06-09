class PlanNotFoundException(Exception):
    pass


class PlanNameAlreadyExistsException(Exception):
    pass


class PlanInactiveException(Exception):
    pass


class InvalidLimitKeyException(Exception):
    pass


class InvalidLimitPeriodException(Exception):
    pass


class InvalidBillingCycleException(Exception):
    pass
