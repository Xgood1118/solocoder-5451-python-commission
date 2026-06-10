from flask import Flask, jsonify, request, send_file
from datetime import date
import os
from app.config import settings, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.models.agent import agent_repository, Agent
from app.models.policy import policy_repository, Policy
from app.services.calculator import MonthlyCalculator
from app.services.statement import statement_service
from app.services.audit import audit_log
from app.services.stats import stats_service
from app.services.email_service import email_service


def create_app():
    app = Flask(__name__)

    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'ok',
            'service': 'commission-calculator',
            'agents': agent_repository.count(),
            'policies': policy_repository.count(),
        })

    @app.route('/calculate', methods=['POST'])
    def calculate_commissions():
        data = request.get_json() or {}
        year = data.get('year')
        month = data.get('month')

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        dedup_count = policy_repository.deduplicate()

        calculator = MonthlyCalculator(year, month)
        results = calculator.calculate_all()
        summary = calculator.get_summary()

        save_result = statement_service.save_batch(results)

        audit_log.save_to_file(year, month)

        return jsonify({
            'status': 'success',
            'summary': summary,
            'results_count': len(results),
            'deduplicated_policies': dedup_count,
            'pdf_generation': {
                'total': save_result['total'],
                'success': save_result['pdf_success'],
                'failed': save_result['pdf_failed'],
                'failed_agents': save_result['failed_agents'],
            },
        })

    @app.route('/agents', methods=['GET'])
    def list_agents():
        agents = agent_repository.list_all()
        return jsonify({
            'total': len(agents),
            'agents': [a.to_dict() for a in agents],
        })

    @app.route('/agents/<agent_id>', methods=['GET'])
    def get_agent(agent_id):
        agent = agent_repository.get(agent_id)
        if not agent:
            return jsonify({'error': '代理人不存在'}), 404
        return jsonify(agent.to_dict())

    @app.route('/agents/<agent_id>/statement', methods=['GET'])
    def get_statement(agent_id):
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        stmt = statement_service.get_statement(agent_id, year, month)
        if not stmt:
            return jsonify({'error': '对账单不存在'}), 404

        return jsonify(stmt)

    @app.route('/agents/<agent_id>/statement/pdf', methods=['GET'])
    def get_statement_pdf(agent_id):
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        pdf_path = statement_service.get_statement_pdf_path(agent_id, year, month)
        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({'error': 'PDF不存在'}), 404

        try:
            return send_file(
                pdf_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f'commission_statement_{agent_id}_{year:04d}{month:02d}.pdf'
            )
        except Exception as e:
            return jsonify({'error': f'PDF下载失败: {str(e)}'}), 500

    @app.route('/agents/<agent_id>/history', methods=['GET'])
    def get_history(agent_id):
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', DEFAULT_PAGE_SIZE, type=int)

        page_size = min(page_size, MAX_PAGE_SIZE)

        agent = agent_repository.get(agent_id)
        if not agent:
            return jsonify({'error': '代理人不存在'}), 404

        history = statement_service.get_history(agent_id, page, page_size)
        return jsonify(history)

    @app.route('/agents/<agent_id>/annual', methods=['GET'])
    def get_annual_settlement(agent_id):
        year = request.args.get('year', type=int)
        if not year:
            year = date.today().year

        agent = agent_repository.get(agent_id)
        if not agent:
            return jsonify({'error': '代理人不存在'}), 404

        settlement = statement_service.get_annual_settlement(agent_id, year)
        return jsonify(settlement)

    @app.route('/policies', methods=['GET'])
    def list_policies():
        agent_id = request.args.get('agent_id')
        if agent_id:
            policies = policy_repository.list_by_agent(agent_id)
        else:
            policies = policy_repository.list_all()

        return jsonify({
            'total': len(policies),
            'policies': [p.to_dict() for p in policies],
        })

    @app.route('/policies/<policy_id>', methods=['GET'])
    def get_policy(policy_id):
        policy = policy_repository.get(policy_id)
        if not policy:
            return jsonify({'error': '保单不存在'}), 404
        return jsonify(policy.to_dict())

    @app.route('/stats', methods=['GET'])
    def get_stats():
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        stats = stats_service.get_monthly_stats(year, month)
        return jsonify(stats)

    @app.route('/stats/levels', methods=['GET'])
    def get_level_stats():
        distribution = stats_service.get_level_distribution()
        return jsonify({'levels': distribution})

    @app.route('/stats/products', methods=['GET'])
    def get_product_stats():
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        products = stats_service.get_product_summary(year, month)
        return jsonify({'products': products})

    @app.route('/audit', methods=['GET'])
    def get_audit_logs():
        agent_id = request.args.get('agent_id')
        log_type = request.args.get('type')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        logs = audit_log.get_all()

        if agent_id:
            logs = [l for l in logs if l['agent_id'] == agent_id]
        if log_type:
            logs = [l for l in logs if l['type'] == log_type]
        if start_date:
            logs = [l for l in logs if l['timestamp'] >= start_date]
        if end_date:
            logs = [l for l in logs if l['timestamp'] <= end_date]

        return jsonify({
            'total': len(logs),
            'logs': logs,
        })

    @app.route('/send-email/<agent_id>', methods=['POST'])
    def send_email(agent_id):
        year = request.args.get('year', type=int)
        month = request.args.get('month', type=int)

        if not year or not month:
            today = date.today()
            if today.month == 1:
                year = today.year - 1
                month = 12
            else:
                year = today.year
                month = today.month - 1

        stmt = statement_service.get_statement(agent_id, year, month)
        if not stmt:
            return jsonify({'error': '对账单不存在'}), 404

        agent = agent_repository.get(agent_id)
        if not agent or not agent.email:
            return jsonify({'error': '代理人邮箱不存在'}), 400

        pdf_path = statement_service.get_statement_pdf_path(agent_id, year, month)
        if not pdf_path or not os.path.exists(pdf_path):
            return jsonify({'error': 'PDF文件不存在'}), 404

        try:
            success = email_service.send_statement_email(
                agent.email,
                agent.name,
                year,
                month,
                stmt,
                pdf_path,
            )
        except Exception as e:
            return jsonify({
                'success': False,
                'error': f'邮件发送异常: {str(e)}',
                'agent_id': agent_id,
                'email': agent.email,
            }), 500

        if not success:
            return jsonify({
                'success': False,
                'error': '邮件发送失败',
                'agent_id': agent_id,
                'email': agent.email,
            }), 500

        return jsonify({
            'success': True,
            'agent_id': agent_id,
            'email': agent.email,
        }), 200

    return app
