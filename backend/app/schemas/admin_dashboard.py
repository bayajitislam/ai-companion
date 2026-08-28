from typing import List, Optional
from pydantic import BaseModel


class DashboardKPIItem(BaseModel):
    key: str
    label: str
    current_value: float
    previous_value: float
    change_pct: float
    trend_direction: str  # "up", "down", "flat"
    formatted_value: str
    formatted_change: str
    unit: Optional[str] = None


class DashboardKPISummary(BaseModel):
    total_users: DashboardKPIItem
    active_users: DashboardKPIItem
    new_users: DashboardKPIItem
    vip_users: DashboardKPIItem
    revenue: DashboardKPIItem
    ai_cost: DashboardKPIItem
    ai_generations: DashboardKPIItem
    guest_conversion: DashboardKPIItem
    pending_reports: DashboardKPIItem
    system_errors: DashboardKPIItem


class DashboardChartPoint(BaseModel):
    date_label: str
    timestamp: str
    new_users: int = 0
    total_users: int = 0
    active_vip_count: int = 0
    new_vips: int = 0
    gross_revenue_usd: float = 0.0
    refund_usd: float = 0.0
    net_revenue_usd: float = 0.0
    ai_cost_usd: float = 0.0
    ai_generations: int = 0
    guest_sessions: int = 0
    guest_signups: int = 0
    guest_conversion_rate_pct: float = 0.0


class DashboardCharts(BaseModel):
    user_growth: List[DashboardChartPoint] = []
    vip_growth: List[DashboardChartPoint] = []
    revenue: List[DashboardChartPoint] = []
    ai_cost: List[DashboardChartPoint] = []
    ai_generations: List[DashboardChartPoint] = []
    guest_conversion: List[DashboardChartPoint] = []
    timeline: List[DashboardChartPoint] = []


class AdminDashboardResponse(BaseModel):
    period: str
    generated_at: str
    kpis: DashboardKPISummary
    charts: DashboardCharts
