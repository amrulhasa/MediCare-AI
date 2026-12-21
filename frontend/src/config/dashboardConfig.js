
/**
 * MediCare AI - Dashboard Role Configuration
 *
 * All operational roles share one Pharmacy Dashboard.
 * This configuration controls frontend visibility only.
 *
 * Backend API permissions remain the actual security layer.
 */

export const OPERATIONAL_ROLES = [
  "pharmacy_owner",
  "manager",
  "pharmacist",
  "cashier",
  "inventory_manager",
  "accountant",
];

/**
 * Dashboard metric visibility by operational role.
 * These rules control frontend visibility only.
 */

export const DASHBOARD_METRICS = {
  total_medicines: OPERATIONAL_ROLES,

  total_stock: OPERATIONAL_ROLES,
  total_stock_value: OPERATIONAL_ROLES,

  total_sales: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],

  total_revenue: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],

  today_sales: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],

  today_revenue: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],

  total_customers: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
  ],

  total_suppliers: [
    "pharmacy_owner",
    "manager",
    "inventory_manager",
  ],

  inventory_alerts: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "inventory_manager",
  ],

  sales_performance: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],

  recent_sales: [
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
  ],
};

export function canViewDashboardMetric(role, metricName) {
  const allowedRoles = DASHBOARD_METRICS[metricName];

  return Array.isArray(allowedRoles) && allowedRoles.includes(role);
}

export const DASHBOARD_MODULES = {
  dashboard: {
    label: "Dashboard",
    roles: OPERATIONAL_ROLES,
  },

  medicines: {
    label: "Medicines",
    read: OPERATIONAL_ROLES,
    write: [
      "pharmacy_owner",
      "manager",
      "inventory_manager",
    ],
  },

  purchases: {
    label: "Purchases",
    roles: [
      "pharmacy_owner",
      "manager",
      "inventory_manager",
    ],
    delete: false,
  },

  suppliers: {
    label: "Suppliers",
    roles: [
      "pharmacy_owner",
      "manager",
      "inventory_manager",
    ],
    delete: false,
  },

  sales: {
    label: "Sales",
    read: [
      "pharmacy_owner",
      "manager",
      "pharmacist",
      "cashier",
      "accountant",
    ],
    create: [
      "pharmacy_owner",
      "manager",
      "pharmacist",
      "cashier",
    ],
    update: [],
    delete: [],
  },

  customers: {
    label: "Customers",
    read: [
      "pharmacy_owner",
      "manager",
      "pharmacist",
      "cashier",
    ],
    write: [
      "pharmacy_owner",
      "manager",
      "cashier",
    ],
    archive: [
      "pharmacy_owner",
      "manager",
    ],
  },

  prescriptions: {
    label: "Prescriptions",
    roles: [
      "pharmacy_owner",
      "manager",
      "pharmacist",
    ],
  },

  reports: {
    label: "Reports",
    reportRoles: {
      monthly_sales: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "cashier",
        "accountant",
      ],

      sales_trend: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "cashier",
        "accountant",
      ],

      top_selling: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "cashier",
        "accountant",
      ],

      stock: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "inventory_manager",
      ],

      purchase: [
        "pharmacy_owner",
        "manager",
        "inventory_manager",
        "accountant",
      ],

      profit: [
        "pharmacy_owner",
        "manager",
        "accountant",
      ],
    },
  },

  ai: {
    label: "AI Assistant",
    features: {
      demand_prediction: [
        "pharmacy_owner",
        "manager",
        "inventory_manager",
      ],

      forecast_history: [
        "pharmacy_owner",
        "manager",
        "inventory_manager",
      ],

      expiry_risk: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "inventory_manager",
      ],

      slow_moving: [
        "pharmacy_owner",
        "manager",
        "inventory_manager",
      ],

      overstock: [
        "pharmacy_owner",
        "manager",
        "inventory_manager",
      ],

      low_stock_risk: [
        "pharmacy_owner",
        "manager",
        "pharmacist",
        "inventory_manager",
      ],

      business_assistant: [
        "pharmacy_owner",
        "manager",
      ],
    },
  },

  staff: {
    label: "Staff Management",
    roles: ["pharmacy_owner"],
  },

  notifications: {
    label: "Notifications",
    roles: OPERATIONAL_ROLES,
  },

  pharmacy: {
    label: "Pharmacy Information",
    read: OPERATIONAL_ROLES,
    write: ["pharmacy_owner"],
  },
};


/**
 * Check whether a role can access a module.
 */
export function canAccessModule(role, moduleName) {
  const module = DASHBOARD_MODULES[moduleName];

  if (!module || !role) {
    return false;
  }

  if (module.roles) {
    return module.roles.includes(role);
  }

  if (module.read) {
    return module.read.includes(role);
  }

  return false;
}


/**
 * Check whether a role can perform an action.
 */
export function canPerform(role, moduleName, action) {
  const module = DASHBOARD_MODULES[moduleName];

  if (!module || !role || !action) {
    return false;
  }

  const allowedRoles = module[action];

  if (!Array.isArray(allowedRoles)) {
    return false;
  }

  return allowedRoles.includes(role);
}


/**
 * Check access to an individual report.
 */
export function canAccessReport(role, reportType) {
  const reportRoles =
    DASHBOARD_MODULES.reports.reportRoles[reportType];

  return Array.isArray(reportRoles)
    && reportRoles.includes(role);
}


/**
 * Check access to an individual AI feature.
 */
export function canAccessAIFeature(role, featureName) {
  const featureRoles =
    DASHBOARD_MODULES.ai.features[featureName];

  return Array.isArray(featureRoles)
    && featureRoles.includes(role);
}
