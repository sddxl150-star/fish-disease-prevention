"""
石斑鱼养殖病害防控智能体
集成水质数据分析和视频行为检测
"""

import pandas as pd
import re
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any
from enum import Enum
import json

class RiskLevel(Enum):
    """风险等级"""
    LOW = "低风险"
    MEDIUM = "中风险"
    HIGH = "高风险"
    NORMAL = "正常"

class BehaviorType(Enum):
    """行为类型"""
    NORMAL = "正常游动"
    BOTTOM_SCRUBBING = "擦底游动"
    ISOLATED_SWIMMING = "离群游动"
    WALL_SWIMMING = "靠壁游动"

@dataclass
class WaterQualityCheck:
    """水质检查结果"""
    parameter: str
    value: float
    unit: str
    status: str  # 正常/警告/危险
    message: str
    suggestion: str

@dataclass
class BehaviorCheck:
    """行为检查结果"""
    behavior_type: BehaviorType
    detected: bool
    confidence: float
    description: str
    possible_causes: List[str]
    suggestions: List[str]

@dataclass
class DiseasePrediction:
    """病害预测结果"""
    disease_name: str
    risk_level: RiskLevel
    probability: float
    symptoms: List[str]
    emergency_actions: List[str]
    prevention_measures: List[str]

@dataclass
class DiagnosisReport:
    """诊断报告"""
    pool_id: str
    water_quality_results: List[WaterQualityCheck] = field(default_factory=list)
    behavior_results: List[BehaviorCheck] = field(default_factory=list)
    disease_predictions: List[DiseasePrediction] = field(default_factory=list)
    overall_risk: RiskLevel = RiskLevel.NORMAL
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)


class WaterQualityAnalyzer:
    """水质分析器"""
    
    # 水质指标阈值定义（基于本体库标准）
    # 溶解氧≥5mg/L、COD≤3mg/L、pH 7.5-8.5、汞≤0.0002mg/L、铅≤0.005mg/L
    # 氨氮≤1mg/L、无机磷≤0.3mg/L、盐度25-35、年平均水温22-30℃
    THRESHOLDS = {
        "水温": {"unit": "℃", "min": 22, "max": 30, "warning_min": 20, "warning_max": 32},
        "盐度": {"unit": "‰", "min": 25, "max": 35, "warning_min": 23, "warning_max": 37},
        "pH": {"unit": "", "min": 7.5, "max": 8.5, "warning_min": 7.0, "warning_max": 9.0},
        "溶氧": {"unit": "mg/L", "min": 5.0, "max": 20.0, "warning_min": 3.0, "warning_max": 25.0},
        "COD": {"unit": "mg/L", "min": 0, "max": 3.0, "warning_max": 5.0},
        "汞": {"unit": "mg/L", "min": 0, "max": 0.0002, "warning_max": 0.0005},
        "铅": {"unit": "mg/L", "min": 0, "max": 0.005, "warning_max": 0.01},
        "无机氮": {"unit": "mg/L", "min": 0, "max": 0.03, "warning_max": 0.05},
        "无机磷": {"unit": "mg/L", "min": 0, "max": 0.3, "warning_max": 0.5},
        "氨氮": {"unit": "mg/L", "min": 0, "max": 1.0, "warning_max": 2.0},
        "亚硝酸盐": {"unit": "mg/L", "min": 0, "max": 0.1, "warning_max": 0.3},
        "弧菌量": {"unit": "个/ml", "min": 0, "max": 1000, "warning_max": 5000}
    }
    
    # 建议库
    SUGGESTIONS = {
        "水温": {
            "high": "开启遮阳网或增加换水频率降低水温，理想范围26-32℃",
            "low": "使用加热设备或加深水位保温，避免低于24℃"
        },
        "盐度": {
            "high": "添加淡水稀释，逐步降低至25-35‰范围",
            "low": "添加海水或海盐调节，逐步提升至25-35‰范围"
        },
        "pH": {
            "high": "使用醋酸或乳酸菌调节，减少藻类繁殖，目标7.0-8.5",
            "low": "使用生石灰或小苏打提高pH，目标7.0-8.5"
        },
        "溶氧": {
            "low": "立即开启增氧机，减少投喂量，必要时大量换水，保持>5mg/L",
            "high": "溶氧充足，保持良好状态"
        },
        "氨氮": {
            "high": "立即换水30-50%，使用硝化细菌，减少投喂，加强增氧，控制<0.3mg/L",
            "low": "氨氮正常，保持良好状态"
        },
        "亚硝酸盐": {
            "high": "立即换水，使用亚硝酸盐降解剂，增氧，控制<0.1mg/L",
            "low": "亚硝酸盐正常，保持良好状态"
        },
        "弧菌量": {
            "high": "使用消毒剂（如二氧化氯），加强换水，投喂免疫增强剂，控制<1000个/ml",
            "low": "弧菌量正常，保持良好状态"
        }
    }
    
    def parse_value(self, value: Any) -> Optional[float]:
        """解析数值，处理特殊字符"""
        if pd.isna(value) or value in ['/', '-', 'NaN', '']:
            return None
        
        value_str = str(value).strip()
        
        # 处理 "<10" 格式
        if value_str.startswith('<'):
            try:
                return float(value_str[1:]) / 2  # 取一半作为估计值
            except:
                return None
        
        # 处理 ">3" 格式
        if value_str.startswith('>'):
            try:
                return float(value_str[1:]) * 1.5  # 取1.5倍作为估计值
            except:
                return None
        
        # 处理普通数字
        try:
            return float(value_str)
        except:
            return None
    
    def analyze(self, data: Dict[str, Any]) -> List[WaterQualityCheck]:
        """分析水质数据"""
        results = []
        
        # 字段映射（从Excel列名到标准名称）
        field_mapping = {
            "水温（℃）": "水温",
            "盐度（‰）": "盐度",
            "pH": "pH",
            "溶氧（mg/L）": "溶氧",
            "氨氮（mg/L）": "氨氮",
            "亚硝酸盐（mg/L）": "亚硝酸盐",
            "弧菌量(个/ml)": "弧菌量"
        }
        
        for excel_field, standard_name in field_mapping.items():
            if excel_field in data:
                raw_value = data[excel_field]
                value = self.parse_value(raw_value)
                
                if value is None:
                    continue
                
                threshold = self.THRESHOLDS.get(standard_name, {})
                unit = threshold.get("unit", "")
                
                # 判断状态
                min_val = threshold.get("min")
                max_val = threshold.get("max")
                warning_min = threshold.get("warning_min")
                warning_max = threshold.get("warning_max")
                
                if min_val is not None and value < min_val:
                    if warning_min is not None and value < warning_min:
                        status = "危险"
                        message = f"{standard_name}过低 ({value}{unit})，严重偏离正常范围"
                        suggestion = self.SUGGESTIONS.get(standard_name, {}).get("low", "请检查并调节")
                    else:
                        status = "警告"
                        message = f"{standard_name}偏低 ({value}{unit})，低于正常范围"
                        suggestion = self.SUGGESTIONS.get(standard_name, {}).get("low", "请检查并调节")
                elif max_val is not None and value > max_val:
                    if warning_max is not None and value > warning_max:
                        status = "危险"
                        message = f"{standard_name}过高 ({value}{unit})，严重超标"
                        suggestion = self.SUGGESTIONS.get(standard_name, {}).get("high", "请检查并调节")
                    else:
                        status = "警告"
                        message = f"{standard_name}偏高 ({value}{unit})，超出正常范围"
                        suggestion = self.SUGGESTIONS.get(standard_name, {}).get("high", "请检查并调节")
                else:
                    status = "正常"
                    message = f"{standard_name}正常 ({value}{unit})"
                    suggestion = "保持良好状态"
                
                results.append(WaterQualityCheck(
                    parameter=standard_name,
                    value=value,
                    unit=unit,
                    status=status,
                    message=message,
                    suggestion=suggestion
                ))
        
        return results


class BehaviorAnalyzer:
    """行为分析器 - 基于视频文件名和本体知识"""
    
    # 行为本体定义
    BEHAVIOR_ONTOLOGY = {
        BehaviorType.BOTTOM_SCRUBBING: {
            "keywords": ["擦底", "沉底", "摩擦"],
            "description": "石斑鱼频繁在池底摩擦身体游动",
            "possible_causes": [
                "体表寄生虫感染（如刺激隐核虫、指环虫）",
                "细菌性皮肤病",
                "水质恶化导致体表黏液异常",
                "外伤或溃疡引起的不适"
            ],
            "suggestions": [
                "立即检查鱼体表是否有寄生虫或病灶",
                "进行水质全面检测，特别关注氨氮和亚硝酸盐",
                "考虑使用适当的杀虫剂或抗菌药物",
                "加强水体消毒，改善水质"
            ]
        },
        BehaviorType.ISOLATED_SWIMMING: {
            "keywords": ["离群", "独游", "分散"],
            "description": "石斑鱼远离群体，独自在角落或水面游动",
            "possible_causes": [
                "病毒性疾病早期（如神经坏死病毒）",
                "细菌性败血症",
                "寄生虫感染导致体力衰弱",
                "水质应激反应",
                "消化系统疾病"
            ],
            "suggestions": [
                "隔离病鱼进行详细检查",
                "检测病毒和细菌指标",
                "检查鳃部和肠道健康状况",
                "调整投喂策略，必要时停食",
                "考虑使用抗病毒或抗菌药物"
            ]
        },
        BehaviorType.WALL_SWIMMING: {
            "keywords": ["靠壁", "贴壁", "沿壁"],
            "description": "石斑鱼沿着池壁持续游动",
            "possible_causes": [
                "水体环境应激",
                "寄生虫感染（鳃部或体表）",
                "缺氧早期症状",
                "新环境适应期行为"
            ],
            "suggestions": [
                "检查溶氧水平，必要时增氧",
                "检查鳃部健康状况",
                "评估水质参数是否适宜",
                "减少外界干扰和应激因素"
            ]
        }
    }
    
    def analyze_from_filename(self, filename: str) -> List[BehaviorCheck]:
        """从视频文件名分析行为"""
        results = []
        
        for behavior_type, info in self.BEHAVIOR_ONTOLOGY.items():
            detected = False
            confidence = 0.0
            
            for keyword in info["keywords"]:
                if keyword in filename:
                    detected = True
                    confidence = 0.85  # 基于关键词匹配的置信度
                    break
            
            results.append(BehaviorCheck(
                behavior_type=behavior_type,
                detected=detected,
                confidence=confidence,
                description=info["description"],
                possible_causes=info["possible_causes"],
                suggestions=info["suggestions"]
            ))
        
        return results
    
    def get_detected_behaviors(self, filename: str) -> List[BehaviorType]:
        """获取检测到的行为类型列表"""
        results = self.analyze_from_filename(filename)
        return [r.behavior_type for r in results if r.detected]


class DiseaseInferenceEngine:
    """病害推理引擎"""
    
    # 病害规则库
    DISEASE_RULES = [
        {
            "name": "病毒性神经坏死病",
            "risk_level": RiskLevel.HIGH,
            "water_indicators": ["氨氮", "溶氧"],
            "water_conditions": lambda checks: any(c.parameter in ["氨氮", "溶氧"] and c.status in ["警告", "危险"] for c in checks),
            "behaviors": [BehaviorType.ISOLATED_SWIMMING],
            "symptoms": ["离群独游", "体色发黑", "螺旋式游动", "食欲减退"],
            "emergency_actions": [
                "立即隔离病鱼",
                "停止投喂",
                "全池消毒",
                "联系兽医确诊"
            ],
            "prevention": [
                "加强苗种检疫",
                "控制养殖密度",
                "保持水质稳定",
                "定期疫苗接种"
            ]
        },
        {
            "name": "寄生虫病（刺激隐核虫/指环虫）",
            "risk_level": RiskLevel.MEDIUM,
            "water_indicators": ["弧菌量"],
            "water_conditions": lambda checks: any(c.parameter == "弧菌量" and c.status in ["警告", "危险"] for c in checks),
            "behaviors": [BehaviorType.BOTTOM_SCRUBBING],
            "symptoms": ["擦底游动", "体表黏液增多", "局部出血", "食欲下降"],
            "emergency_actions": [
                "显微镜检查确认虫种",
                "针对性使用杀虫剂",
                "改善水质",
                "加强营养"
            ],
            "prevention": [
                "定期驱虫",
                "控制养殖密度",
                "保持良好水质",
                "新鱼入池前检疫"
            ]
        },
        {
            "name": "细菌性败血症",
            "risk_level": RiskLevel.HIGH,
            "water_indicators": ["弧菌量", "氨氮"],
            "water_conditions": lambda checks: any(c.parameter in ["弧菌量", "氨氮"] and c.status in ["警告", "危险"] for c in checks),
            "behaviors": [BehaviorType.ISOLATED_SWIMMING, BehaviorType.BOTTOM_SCRUBBING],
            "symptoms": ["离群", "体表出血", "鳃盖充血", "肛门红肿"],
            "emergency_actions": [
                "药敏试验选择抗生素",
                "全池泼洒抗菌药物",
                "投喂药饵",
                "大量换水"
            ],
            "prevention": [
                "定期消毒",
                "避免鱼体受伤",
                "控制投喂量",
                "监测弧菌数量"
            ]
        },
        {
            "name": "水质应激综合征",
            "risk_level": RiskLevel.MEDIUM,
            "water_indicators": ["pH", "溶氧", "氨氮", "亚硝酸盐"],
            "water_conditions": lambda checks: sum(1 for c in checks if c.parameter in ["pH", "溶氧", "氨氮", "亚硝酸盐"] and c.status in ["警告", "危险"]) >= 2,
            "behaviors": [BehaviorType.WALL_SWIMMING, BehaviorType.ISOLATED_SWIMMING],
            "symptoms": ["靠壁游动", "呼吸急促", "体色变淡", "反应迟钝"],
            "emergency_actions": [
                "大量换水",
                "开启增氧设备",
                "调节pH值",
                "使用水质改良剂"
            ],
            "prevention": [
                "定期监测水质",
                "科学投喂",
                "及时清污",
                "保持水体流动"
            ]
        }
    ]
    
    def infer(self, water_checks: List[WaterQualityCheck], 
              behavior_checks: List[BehaviorCheck]) -> List[DiseasePrediction]:
        """推理可能的病害"""
        predictions = []
        
        detected_behaviors = [b.behavior_type for b in behavior_checks if b.detected]
        
        for rule in self.DISEASE_RULES:
            # 检查水质条件
            water_match = rule["water_conditions"](water_checks)
            
            # 检查行为条件
            behavior_match = any(b in detected_behaviors for b in rule["behaviors"])
            
            # 计算概率
            if water_match and behavior_match:
                probability = 0.85
            elif water_match:
                probability = 0.60
            elif behavior_match:
                probability = 0.55
            else:
                continue
            
            predictions.append(DiseasePrediction(
                disease_name=rule["name"],
                risk_level=rule["risk_level"],
                probability=probability,
                symptoms=rule["symptoms"],
                emergency_actions=rule["emergency_actions"],
                prevention_measures=rule["prevention"]
            ))
        
        # 按概率排序
        predictions.sort(key=lambda x: x.probability, reverse=True)
        return predictions


class FishDiseaseAgent:
    """石斑鱼病害防控智能体主类"""
    
    def __init__(self):
        self.water_analyzer = WaterQualityAnalyzer()
        self.behavior_analyzer = BehaviorAnalyzer()
        self.inference_engine = DiseaseInferenceEngine()
    
    def diagnose(self, pool_data: Dict[str, Any], 
                 video_filenames: List[str] = None) -> DiagnosisReport:
        """
        执行诊断
        
        Args:
            pool_data: 水质数据字典
            video_filenames: 视频文件名列表
        
        Returns:
            DiagnosisReport: 诊断报告
        """
        # 使用"系统"列作为池号（如A1, A2, B1等），如果不存在则使用"池号"列
        pool_id = pool_data.get("系统", "")
        if not pool_id or str(pool_id) in ['nan', '/', '-']:
            pool_id = pool_data.get("池号", "未知")
        report = DiagnosisReport(pool_id=str(pool_id))
        
        # 1. 分析水质
        report.water_quality_results = self.water_analyzer.analyze(pool_data)
        
        # 2. 分析行为
        if video_filenames:
            for filename in video_filenames:
                behavior_results = self.behavior_analyzer.analyze_from_filename(filename)
                report.behavior_results.extend(behavior_results)
        
        # 3. 病害推理
        report.disease_predictions = self.inference_engine.infer(
            report.water_quality_results,
            report.behavior_results
        )
        
        # 4. 确定整体风险等级
        report.overall_risk = self._calculate_overall_risk(report)
        
        # 5. 生成总结和建议
        report.summary = self._generate_summary(report)
        report.recommendations = self._generate_recommendations(report)
        
        return report
    
    def _calculate_overall_risk(self, report: DiagnosisReport) -> RiskLevel:
        """计算整体风险等级"""
        # 检查是否有危险级别的水质指标
        dangerous_water = any(r.status == "危险" for r in report.water_quality_results)
        warning_water = any(r.status == "警告" for r in report.water_quality_results)
        
        # 检查是否有异常行为
        abnormal_behavior = any(r.detected for r in report.behavior_results)
        
        # 检查病害预测
        high_risk_disease = any(p.risk_level == RiskLevel.HIGH for p in report.disease_predictions)
        medium_risk_disease = any(p.risk_level == RiskLevel.MEDIUM for p in report.disease_predictions)
        
        if dangerous_water or high_risk_disease:
            return RiskLevel.HIGH
        elif warning_water or abnormal_behavior or medium_risk_disease:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.NORMAL
    
    def _generate_summary(self, report: DiagnosisReport) -> str:
        """生成诊断总结"""
        parts = []
        
        # 水质总结
        abnormal_water = [r for r in report.water_quality_results if r.status in ["警告", "危险"]]
        if abnormal_water:
            params = ", ".join([r.parameter for r in abnormal_water])
            parts.append(f"水质异常指标：{params}")
        else:
            parts.append("水质各项指标正常")
        
        # 行为总结
        detected_behaviors = [r for r in report.behavior_results if r.detected]
        if detected_behaviors:
            behaviors = ", ".join([r.behavior_type.value for r in detected_behaviors])
            parts.append(f"检测到异常行为：{behaviors}")
        else:
            parts.append("未检测到明显异常行为")
        
        # 病害总结
        if report.disease_predictions:
            diseases = ", ".join([p.disease_name for p in report.disease_predictions[:2]])
            parts.append(f"可能病害：{diseases}")
        
        return "；".join(parts)
    
    def _generate_recommendations(self, report: DiagnosisReport) -> List[str]:
        """生成综合建议"""
        recommendations = []
        
        # 基于水质异常的建议
        for water_check in report.water_quality_results:
            if water_check.status in ["警告", "危险"]:
                recommendations.append(f"【{water_check.parameter}】{water_check.suggestion}")
        
        # 基于异常行为的建议
        for behavior_check in report.behavior_results:
            if behavior_check.detected:
                recommendations.append(f"【{behavior_check.behavior_type.value}】建议：{behavior_check.suggestions[0]}")
        
        # 基于病害预测的建议
        for prediction in report.disease_predictions[:2]:
            recommendations.append(f"【{prediction.disease_name}】紧急措施：{prediction.emergency_actions[0]}")
        
        return recommendations


# 便捷函数
def create_agent() -> FishDiseaseAgent:
    """创建智能体实例"""
    return FishDiseaseAgent()


def format_report(report: DiagnosisReport) -> str:
    """格式化诊断报告为字符串"""
    lines = []
    lines.append("=" * 60)
    lines.append(f"石斑鱼养殖病害防控诊断报告 - 池号：{report.pool_id}")
    lines.append("=" * 60)
    
    # 整体风险
    lines.append(f"\n【整体风险等级】{report.overall_risk.value}")
    lines.append(f"\n【诊断总结】{report.summary}")
    
    # 水质分析
    lines.append("\n" + "-" * 40)
    lines.append("【水质指标分析】")
    lines.append("-" * 40)
    for result in report.water_quality_results:
        status_icon = "✓" if result.status == "正常" else "⚠" if result.status == "警告" else "✗"
        lines.append(f"{status_icon} {result.message}")
    
    # 行为分析
    lines.append("\n" + "-" * 40)
    lines.append("【行为异常检测】")
    lines.append("-" * 40)
    if any(r.detected for r in report.behavior_results):
        for result in report.behavior_results:
            if result.detected:
                lines.append(f"✗ 检测到：{result.behavior_type.value}")
                lines.append(f"  描述：{result.description}")
                lines.append(f"  可能原因：{', '.join(result.possible_causes[:2])}")
    else:
        lines.append("✓ 未检测到明显异常行为")
    
    # 病害预测
    lines.append("\n" + "-" * 40)
    lines.append("【病害风险预测】")
    lines.append("-" * 40)
    if report.disease_predictions:
        for pred in report.disease_predictions[:3]:
            lines.append(f"\n{pred.risk_level.value} - {pred.disease_name} (概率: {pred.probability:.0%})")
            lines.append(f"  典型症状：{', '.join(pred.symptoms[:3])}")
    else:
        lines.append("暂未发现明显病害风险")
    
    # 综合建议
    lines.append("\n" + "-" * 40)
    lines.append("【防控建议】")
    lines.append("-" * 40)
    for i, rec in enumerate(report.recommendations[:5], 1):
        lines.append(f"{i}. {rec}")
    
    lines.append("\n" + "=" * 60)
    return "\n".join(lines)
