import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'

import { main, validateSpringStructure } from './validate-spring-structure.mjs'

function write(root, rel, text) {
  const file = path.join(root, rel)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

function app(root) {
  write(
    root,
    'src/main/java/com/example/store/StoreApplication.java',
    `package com.example.store;

import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class StoreApplication {}
`,
  )
}

test('accepts a layered Spring target', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(root, 'src/main/java/com/example/store/web/OrdersController.java', 'package com.example.store.web;\n@org.springframework.web.bind.annotation.RestController\npublic class OrdersController {}\n')
  write(root, 'src/main/java/com/example/store/service/OrderService.java', 'package com.example.store.service;\n@org.springframework.stereotype.Service\npublic class OrderService {}\n')
  write(root, 'src/main/java/com/example/store/repository/OrderRepository.java', 'package com.example.store.repository;\npublic interface OrderRepository extends JpaRepository<OrderEntity, Long> {}\n')
  write(root, 'src/main/java/com/example/store/entity/OrderEntity.java', 'package com.example.store.entity;\n@jakarta.persistence.Entity\npublic class OrderEntity {}\n')
  assert.deepEqual(validateSpringStructure(root), [])
})

test('rejects monolithic Application.java implementation code', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  write(
    root,
    'src/main/java/com/example/store/StoreApplication.java',
    `package com.example.store;

@org.springframework.boot.autoconfigure.SpringBootApplication
public class StoreApplication {}

@org.springframework.web.bind.annotation.RestController
class StoreController {}

@org.springframework.stereotype.Service
class OrderService {}
`,
  )
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /multiple top-level types/)
  assert.match(problems, /Application\.java must not contain @RestController/)
  assert.match(problems, /Application\.java must not contain @Service/)
})

test('rejects root-package and misplaced Spring stereotypes', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(root, 'src/main/java/com/example/store/OrdersController.java', 'package com.example.store;\n@org.springframework.web.bind.annotation.RestController\npublic class OrdersController {}\n')
  write(root, 'src/main/java/com/example/store/web/OrderService.java', 'package com.example.store.web;\n@org.springframework.stereotype.Service\npublic class OrderService {}\n')
  write(root, 'src/main/java/com/example/store/service/OrderRepository.java', 'package com.example.store.service;\npublic interface OrderRepository extends JpaRepository<OrderEntity, Long> {}\n')
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /root package/)
  assert.match(problems, /@RestController classes must be under the web package/)
  assert.match(problems, /@Service classes must be under the service package/)
  assert.match(problems, /JpaRepository interfaces must be under the repository package/)
})

test('rejects controllers with repository or JDBC dependencies', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  write(
    root,
    'src/main/java/com/example/store/web/OrdersController.java',
    `package com.example.store.web;

import com.example.store.repository.OrderRepository;
import org.springframework.jdbc.core.JdbcTemplate;

@org.springframework.web.bind.annotation.RestController
public class OrdersController {
  private final OrderRepository orders;
  private final JdbcTemplate jdbc;
  public OrdersController(OrderRepository orders, JdbcTemplate jdbc) {
    this.orders = orders;
    this.jdbc = jdbc;
  }
}
`,
  )
  write(root, 'src/main/java/com/example/store/repository/OrderRepository.java', 'package com.example.store.repository;\npublic interface OrderRepository {}\n')
  const problems = validateSpringStructure(root).join('\n')
  assert.match(problems, /web classes must not depend on the repository package/)
  assert.match(problems, /web classes must not use JDBC, JPA or DataSource APIs directly/)
})

test('main returns 3 for structure failures and 0 for valid targets', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'spring-structure-'))
  app(root)
  const log = console.log
  const error = console.error
  console.log = () => {}
  console.error = () => {}
  try {
    assert.equal(main([root]), 0)
    write(root, 'src/main/java/com/example/store/Bad.java', 'package com.example.store;\npublic class Bad {}\n')
    assert.equal(main([root]), 3)
  } finally {
    console.log = log
    console.error = error
  }
})
