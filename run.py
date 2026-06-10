from app import create_app, settings
from app.utils.sample_data import init_sample_data


def main():
    print("正在初始化模拟数据...")
    result = init_sample_data()
    print(f"数据初始化完成：{result['agents']} 个代理人，{result['policies']} 张保单")

    app = create_app()

    print(f"启动服务，端口: {settings.FLASK_PORT}")
    app.run(host='0.0.0.0', port=settings.FLASK_PORT, debug=True)


if __name__ == '__main__':
    main()
