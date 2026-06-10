import os
import json
from datetime import date
from typing import List, Dict, Optional
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from app.config import settings, CHINESE_FONT_PATHS, DEFAULT_PAGE_SIZE


class PDFGenerator:
    def __init__(self):
        self._font_registered = False
        self._font_name = 'Helvetica'

    def _register_font(self):
        if self._font_registered:
            return

        for font_path in CHINESE_FONT_PATHS:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                    self._font_name = 'ChineseFont'
                    self._font_registered = True
                    break
                except Exception:
                    continue

        if not self._font_registered:
            self._font_name = 'Helvetica'
            self._font_registered = True

    def generate_statement_pdf(self, statement_data: Dict, output_path: str):
        self._register_font()

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=20 * mm,
            leftMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontName=self._font_name,
            fontSize=18,
            spaceAfter=10,
        )
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontName=self._font_name,
            fontSize=10,
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=self._font_name,
            fontSize=12,
            spaceBefore=10,
            spaceAfter=5,
        )

        story = []

        story.append(Paragraph('保险代理人佣金对账单', title_style))
        story.append(Spacer(1, 5))

        agent = statement_data
        header_data = [
            ['代理人姓名:', agent['agent_name'], '代理人编号:', agent['agent_id']],
            ['职级:', agent['level_name'], '结算月份:', f"{agent['year']}年{agent['month']}月"],
        ]
        header_table = Table(header_data, colWidths=[25*mm, 50*mm, 25*mm, 50*mm])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self._font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 10))

        story.append(Paragraph('一、保单佣金明细', heading_style))

        commission = statement_data.get('commission', {})
        policy_commissions = commission.get('policy_commissions', [])

        if policy_commissions:
            table_data = [
                ['保单号', '险种', '保费', '保单年度', 'FYC', 'RYC', '小计']
            ]
            for pc in policy_commissions:
                table_data.append([
                    pc['policy_id'],
                    pc['product_name'],
                    f"{pc['premium']:.2f}",
                    f"第{pc['policy_year']}年",
                    f"{pc['fyc']:.2f}",
                    f"{pc['ryc']:.2f}",
                    f"{pc['total_commission']:.2f}",
                ])

            table = Table(table_data, colWidths=[28*mm, 20*mm, 20*mm, 20*mm, 18*mm, 18*mm, 20*mm])
            table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), self._font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            story.append(table)
        else:
            story.append(Paragraph('本月无保单佣金记录', normal_style))

        story.append(Spacer(1, 10))

        story.append(Paragraph('二、奖金明细', heading_style))
        bonuses = statement_data.get('bonuses', {})
        bonus_data = [
            ['项目', '金额', '说明'],
            ['业绩奖金', f"{bonuses.get('performance_bonus', {}).get('bonus', 0):.2f}", '年度FYP达标奖金'],
            ['管理津贴', f"{bonuses.get('management_allowance', {}).get('allowance', 0):.2f}", '团队业绩计提'],
            ['晋升奖金', f"{bonuses.get('promotion_bonus', {}).get('bonus', 0):.2f}", '职级晋升奖励'],
            ['季度竞赛奖', f"{bonuses.get('quarterly_contest_bonus', 0):.2f}", '业绩排名奖励'],
            ['奖金合计', f"{bonuses.get('total_bonus', 0):.2f}", ''],
        ]
        bonus_table = Table(bonus_data, colWidths=[40*mm, 30*mm, 60*mm])
        bonus_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self._font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('BACKGROUND', (0, -1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(bonus_table)

        story.append(Spacer(1, 10))

        story.append(Paragraph('三、扣款明细', heading_style))
        deductions = statement_data.get('deductions', {})
        deduction_data = [
            ['项目', '笔数', '金额', '说明'],
            ['退保追回', len(deductions.get('surrender_details', [])), f"{deductions.get('surrender_recovery', 0):.2f}", '保单退保佣金追回'],
            ['投诉罚款', deductions.get('complaint_count', 0), f"{deductions.get('complaint_fines', 0):.2f}", '客户投诉处罚'],
            ['违规处罚', deductions.get('violation_count', 0), f"{deductions.get('violation_fines', 0):.2f}", '违规行为处罚'],
            ['扣款合计', '', f"{deductions.get('total_deductions', 0):.2f}", ''],
        ]
        ded_table = Table(deduction_data, colWidths=[30*mm, 20*mm, 30*mm, 50*mm])
        ded_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self._font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('BACKGROUND', (0, -1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 1), (2, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TEXTCOLOR', (2, 1), (2, -2), colors.red),
        ]))
        story.append(ded_table)

        story.append(Spacer(1, 15))

        story.append(Paragraph('四、汇总', heading_style))
        summary_data = [
            ['应发佣金', f"{statement_data.get('gross_commission', 0):.2f} 元"],
            ['扣发合计', f"{statement_data.get('total_deductions', 0):.2f} 元"],
            ['实发佣金', f"{statement_data.get('net_commission', 0):.2f} 元"],
        ]
        summary_table = Table(summary_data, colWidths=[40*mm, 60*mm])
        summary_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self._font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTSIZE', (0, -1), (-1, -1), 14),
        ]))
        story.append(summary_table)

        story.append(Spacer(1, 20))
        story.append(Paragraph('备注：本对账单由系统自动生成，如有疑问请联系人事行政部。', normal_style))

        doc.build(story)
        return output_path


class StatementService:
    def __init__(self):
        self.pdf_generator = PDFGenerator()
        self._statements: Dict[str, Dict[str, Dict]] = {}
        self._ensure_dirs()

    def _ensure_dirs(self):
        os.makedirs(settings.STATEMENTS_DIR, exist_ok=True)
        os.makedirs(settings.DATA_DIR, exist_ok=True)

    def _get_month_key(self, year: int, month: int) -> str:
        return f"{year:04d}-{month:02d}"

    def save_statement(self, statement_data: Dict) -> str:
        agent_id = statement_data['agent_id']
        year = statement_data['year']
        month = statement_data['month']
        month_key = self._get_month_key(year, month)

        if agent_id not in self._statements:
            self._statements[agent_id] = {}
        self._statements[agent_id][month_key] = statement_data

        month_dir = os.path.join(
            settings.STATEMENTS_DIR,
            f"{year:04d}_{month:02d}"
        )
        os.makedirs(month_dir, exist_ok=True)

        json_path = os.path.join(
            month_dir,
            f"statement_{agent_id}.json"
        )
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(statement_data, f, ensure_ascii=False, indent=2)

        pdf_path = os.path.join(
            month_dir,
            f"statement_{agent_id}.pdf"
        )
        self.pdf_generator.generate_statement_pdf(statement_data, pdf_path)

        return pdf_path

    def get_statement(self, agent_id: str, year: int, month: int) -> Optional[Dict]:
        month_key = self._get_month_key(year, month)

        if agent_id in self._statements and month_key in self._statements[agent_id]:
            return self._statements[agent_id][month_key]

        json_path = os.path.join(
            settings.STATEMENTS_DIR,
            f"{year:04d}_{month:02d}",
            f"statement_{agent_id}.json"
        )
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if agent_id not in self._statements:
                self._statements[agent_id] = {}
            self._statements[agent_id][month_key] = data
            return data

        return None

    def get_statement_pdf_path(self, agent_id: str, year: int, month: int) -> Optional[str]:
        pdf_path = os.path.join(
            settings.STATEMENTS_DIR,
            f"{year:04d}_{month:02d}",
            f"statement_{agent_id}.pdf"
        )
        if os.path.exists(pdf_path):
            return pdf_path
        return None

    def get_history(
        self,
        agent_id: str,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> Dict:
        all_keys = self._get_all_months_for_agent(agent_id)
        all_keys_sorted = sorted(all_keys, reverse=True)

        total = len(all_keys_sorted)
        start = (page - 1) * page_size
        end = start + page_size
        page_keys = all_keys_sorted[start:end]

        statements = []
        for key in page_keys:
            year, month = key.split('-')
            stmt = self.get_statement(agent_id, int(year), int(month))
            if stmt:
                statements.append({
                    'year': stmt['year'],
                    'month': stmt['month'],
                    'gross_commission': stmt['gross_commission'],
                    'total_deductions': stmt['total_deductions'],
                    'net_commission': stmt['net_commission'],
                    'annual_fyp': stmt.get('annual_fyp', 0),
                })

        return {
            'items': statements,
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size,
        }

    def get_annual_settlement(self, agent_id: str, year: int) -> Dict:
        total_gross = 0.0
        total_deductions = 0.0
        total_net = 0.0
        total_fyp = 0.0
        month_count = 0
        months = []

        for month in range(1, 13):
            stmt = self.get_statement(agent_id, year, month)
            if stmt:
                total_gross += stmt['gross_commission']
                total_deductions += stmt['total_deductions']
                total_net += stmt['net_commission']
                total_fyp += stmt.get('annual_fyp', 0)
                month_count += 1
                months.append({
                    'month': month,
                    'gross_commission': stmt['gross_commission'],
                    'total_deductions': stmt['total_deductions'],
                    'net_commission': stmt['net_commission'],
                })

        return {
            'agent_id': agent_id,
            'year': year,
            'month_count': month_count,
            'total_gross_commission': round(total_gross, 2),
            'total_deductions': round(total_deductions, 2),
            'total_net_commission': round(total_net, 2),
            'total_annual_fyp': round(total_fyp / month_count, 2) if month_count else 0,
            'months': months,
        }

    def _get_all_months_for_agent(self, agent_id: str) -> List[str]:
        months = set()

        if agent_id in self._statements:
            months.update(self._statements[agent_id].keys())

        statements_dir = settings.STATEMENTS_DIR
        if os.path.exists(statements_dir):
            for month_dir in os.listdir(statements_dir):
                full_path = os.path.join(statements_dir, month_dir)
                if os.path.isdir(full_path):
                    json_file = os.path.join(full_path, f"statement_{agent_id}.json")
                    if os.path.exists(json_file):
                        parts = month_dir.split('_')
                        if len(parts) == 2:
                            year, month = parts
                            months.add(f"{int(year):04d}-{int(month):02d}")

        return list(months)

    def save_batch(self, results: Dict[str, Dict]):
        for agent_id, result in results.items():
            self.save_statement(result)


statement_service = StatementService()
