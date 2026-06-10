import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import Optional
from app.config import settings


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.smtp_from = settings.SMTP_FROM

    def send_statement_email(
        self,
        to_email: str,
        agent_name: str,
        year: int,
        month: int,
        statement_data: dict,
        pdf_path: str,
    ) -> bool:
        if not to_email:
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_from
            msg['To'] = to_email
            msg['Subject'] = f"{year}年{month}月 佣金对账单 - {agent_name}"

            body = self._generate_email_body(agent_name, year, month, statement_data)
            msg.attach(MIMEText(body, 'plain', 'utf-8'))

            if os.path.exists(pdf_path):
                with open(pdf_path, 'rb') as f:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(f.read())
                encoders.encode_base64(part)
                filename = f"佣金对账单_{agent_name}_{year:04d}{month:02d}.pdf"
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{filename}"'
                )
                msg.attach(part)

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.smtp_user:
                    server.starttls()
                    server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            return True
        except Exception as e:
            print(f"邮件发送失败: {e}")
            return False

    def _generate_email_body(self, agent_name: str, year: int, month: int, data: dict) -> str:
        commission = data.get('commission', {})
        bonuses = data.get('bonuses', {})
        deductions = data.get('deductions', {})

        body = f"""
尊敬的 {agent_name} 您好！

{year}年{month}月佣金对账单已生成，详情请查看附件PDF。

==== 佣金汇总 ====
应发佣金：{data.get('gross_commission', 0):.2f} 元
扣款合计：{data.get('total_deductions', 0):.2f} 元
实发佣金：{data.get('net_commission', 0):.2f} 元

==== 明细 ====
首年佣金(FYC)：{commission.get('total_fyc', 0):.2f} 元
续期佣金(RYC)：{commission.get('total_ryc', 0):.2f} 元
业绩奖金：{bonuses.get('performance_bonus', {}).get('bonus', 0):.2f} 元
管理津贴：{bonuses.get('management_allowance', {}).get('allowance', 0):.2f} 元
退保追回：{deductions.get('surrender_recovery', 0):.2f} 元
投诉罚款：{deductions.get('complaint_fines', 0):.2f} 元
违规处罚：{deductions.get('violation_fines', 0):.2f} 元

本月年度累计FYP：{data.get('annual_fyp', 0):.2f} 元

如有疑问，请联系人事行政部。

此邮件由系统自动发送，请勿直接回复。
"""
        return body.strip()

    def send_batch_statements(self, results: dict, statement_service) -> dict:
        success_count = 0
        fail_count = 0
        failures = []

        for agent_id, data in results.items():
            pdf_path = statement_service.get_statement_pdf_path(
                agent_id, data['year'], data['month']
            )
            agent_email = data.get('email')

            if not agent_email or not pdf_path:
                fail_count += 1
                failures.append({'agent_id': agent_id, 'reason': '无邮箱或PDF'})
                continue

            success = self.send_statement_email(
                agent_email,
                data['agent_name'],
                data['year'],
                data['month'],
                data,
                pdf_path,
            )
            if success:
                success_count += 1
            else:
                fail_count += 1
                failures.append({'agent_id': agent_id, 'reason': '发送失败'})

        return {
            'total': len(results),
            'success': success_count,
            'failed': fail_count,
            'failures': failures,
        }


email_service = EmailService()
