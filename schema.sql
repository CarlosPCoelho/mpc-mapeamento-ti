CREATE TABLE IF NOT EXISTS estacoes_trabalho (
    id SERIAL PRIMARY KEY,
    codigo_mesa VARCHAR(50) NOT NULL,
    tipo_dispositivo VARCHAR(30) DEFAULT 'PC',
    responsavel VARCHAR(100),
    ip_maquina VARCHAR(50),
    status_rede VARCHAR(20),
    estado_monitoramento VARCHAR(40) DEFAULT 'Ativo',
    conta_office VARCHAR(120) DEFAULT 'Não informada',
    monitores_conectados VARCHAR(60) DEFAULT '1x Monitor',
    marca_dispositivo VARCHAR(60) DEFAULT 'Genérico',
    coordenada_x INT,
    coordenada_y INT
);

INSERT INTO estacoes_trabalho (
    codigo_mesa, tipo_dispositivo, responsavel, ip_maquina, status_rede,
    estado_monitoramento, conta_office, monitores_conectados, marca_dispositivo,
    coordenada_x, coordenada_y
) VALUES
('Mesa-01', 'PC', 'Carlos Coelho', '192.168.1.15', 'Online', 'Ativo', 'carlos@escritorio.com.br', '2x Full HD', 'Dell', 100, 120),
('Switch-01', 'Switch', 'Infra Rede', '192.168.1.2', 'Online', 'Ativo', 'N/A', 'N/A', 'Cisco', 520, 80),
('Sala-02', 'Sensor', 'Facilities', '192.168.1.50', 'Alerta', 'Pendente', 'N/A', 'N/A', 'Genérico', 460, 220),
('Mesa-06', 'Notebook', 'Beatriz Costa', '192.168.1.25', 'Offline', 'Sem Agente', 'beatriz@escritorio.com.br', '1x Monitor', 'Lenovo', 340, 230);