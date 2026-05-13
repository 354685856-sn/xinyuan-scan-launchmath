import SwiftUI

struct ContentView: View {
    @State private var store = ScenarioStore()
    @State private var selectedTab = 0

    private var plan: LaunchPlan { store.plan }

    var body: some View {
        TabView(selection: $selectedTab) {
            NavigationStack {
                DashboardView(store: store)
            }
            .tabItem { Label("Plan", systemImage: "chart.line.uptrend.xyaxis") }
            .tag(0)

            NavigationStack {
                PriceTableView(plan: plan)
            }
            .tabItem { Label("Prices", systemImage: "list.bullet.rectangle") }
            .tag(1)

            NavigationStack {
                StoreCopyView(plan: plan)
            }
            .tabItem { Label("Store", systemImage: "bag") }
            .tag(2)
        }
    }
}

private struct DashboardView: View {
    @Bindable var store: ScenarioStore

    private var plan: LaunchPlan { store.plan }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                header
                RecommendationView(plan: plan)
                metricGrid
                AccountLoopView(plan: plan)
                AssumptionsView(store: store)
                RevenueCurveView(plan: plan)
            }
            .padding(16)
        }
        .navigationTitle("LaunchMath")
        .toolbar {
            Button("Reset") {
                store.reset()
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Paid app break-even")
                .font(.system(.largeTitle, design: .rounded, weight: .bold))
            Text("Price the launch before App Store Connect locks in the wrong bet.")
                .font(.callout)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var metricGrid: some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 150), spacing: 12)], spacing: 12) {
            MetricTile(title: "Break even", value: "\(plan.breakEvenDownloads)", footnote: "downloads")
            MetricTile(title: "3x account goal", value: "\(plan.targetDownloads)", footnote: "downloads")
            MetricTile(title: "Net per sale", value: LaunchMath.formatCurrency(plan.netPerDownload), footnote: "after Apple/refunds")
            MetricTile(
                title: "Expected profit",
                value: LaunchMath.formatCurrency(plan.expectedProfit),
                footnote: "\(plan.expectedDownloads) downloads"
            )
        }
    }
}

private struct RecommendationView: View {
    let plan: LaunchPlan

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .firstTextBaseline) {
                Text(plan.recommendation.rawValue)
                    .font(.system(.title2, design: .rounded, weight: .bold))
                Spacer()
                Text("\(plan.breakEvenDownloads) / \(plan.targetDownloads)")
                    .font(.headline.monospacedDigit())
                    .foregroundStyle(.secondary)
            }
            Text(plan.recommendation.summary)
                .font(.callout)
                .foregroundStyle(.secondary)
            Text("Break-even / target downloads")
                .font(.caption)
                .foregroundStyle(.tertiary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(16)
        .background(recommendationColor.opacity(0.14), in: RoundedRectangle(cornerRadius: 8))
        .overlay {
            RoundedRectangle(cornerRadius: 8)
                .stroke(recommendationColor.opacity(0.35))
        }
    }

    private var recommendationColor: Color {
        switch plan.recommendation {
        case .strong:
            .green
        case .viable:
            .blue
        case .underpriced:
            .orange
        case .unknown:
            .gray
        }
    }
}

private struct AccountLoopView: View {
    let plan: LaunchPlan

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader("Account loop")
            ForEach(plan.accountLoopMilestones) { milestone in
                HStack {
                    Text("\(milestone.multiple)x")
                        .font(.headline.monospacedDigit())
                        .frame(width: 42, alignment: .leading)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(LaunchMath.formatCurrency(milestone.revenueGoal))
                            .font(.subheadline.weight(.semibold))
                        Text("developer-account multiple")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text("\(milestone.downloads)")
                        .font(.headline.monospacedDigit())
                    Text("downloads")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                .padding(.vertical, 2)
            }
        }
        .padding(16)
        .background(.background, in: RoundedRectangle(cornerRadius: 8))
        .overlay {
            RoundedRectangle(cornerRadius: 8)
                .stroke(.quaternary)
        }
    }
}

private struct AssumptionsView: View {
    @Bindable var store: ScenarioStore

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            SectionHeader("Assumptions")

            Picker("Paid download price", selection: $store.price) {
                ForEach(LaunchMath.pricePoints, id: \.self) { price in
                    Text(LaunchMath.formatCurrency(price)).tag(price)
                }
            }
            .pickerStyle(.menu)

            VStack(alignment: .leading, spacing: 8) {
                LabelRow("Apple commission", value: LaunchMath.formatPercent(store.appleCommission))
                Slider(value: $store.appleCommission, in: 0.15...0.30, step: 0.15)
            }

            VStack(alignment: .leading, spacing: 8) {
                LabelRow("Refund rate", value: LaunchMath.formatPercent(store.refundRate))
                Slider(value: $store.refundRate, in: 0...0.20, step: 0.01)
            }

            Stepper(value: $store.fixedCost, in: 0...999, step: 10) {
                LabelRow("Fixed cost", value: LaunchMath.formatCurrency(store.fixedCost))
            }

            Stepper(value: $store.targetProfit, in: 0...4999, step: 25) {
                LabelRow("Profit target", value: LaunchMath.formatCurrency(store.targetProfit))
            }

            Stepper(value: $store.expectedDownloads, in: 0...10000, step: 5) {
                LabelRow("Expected downloads", value: "\(store.expectedDownloads)")
            }
        }
        .padding(16)
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 8))
    }
}

private struct RevenueCurveView: View {
    let plan: LaunchPlan

    private var points: [Int] {
        [5, 10, 25, 50, 100, 250, 500, 1000]
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader("Download checkpoints")
            ForEach(points, id: \.self) { downloads in
                let profit = Double(downloads) * plan.netPerDownload - plan.fixedCost
                HStack {
                    Text("\(downloads)")
                        .font(.headline)
                        .frame(width: 54, alignment: .leading)
                    GeometryReader { geometry in
                        let width = barWidth(value: profit, totalWidth: geometry.size.width)
                        Capsule()
                            .fill(profit >= 0 ? Color.green : Color.red)
                            .frame(width: width, height: 10)
                            .frame(maxHeight: .infinity, alignment: .center)
                    }
                    .frame(height: 18)
                    Text(LaunchMath.formatCurrency(profit))
                        .font(.subheadline.monospacedDigit())
                        .foregroundStyle(profit >= 0 ? .primary : .secondary)
                        .frame(width: 96, alignment: .trailing)
                }
            }
        }
        .padding(16)
        .background(.background, in: RoundedRectangle(cornerRadius: 8))
        .overlay {
            RoundedRectangle(cornerRadius: 8)
                .stroke(.quaternary)
        }
    }

    private func barWidth(value: Double, totalWidth: Double) -> Double {
        let maxMagnitude = max(plan.fixedCost * 3, 1)
        let ratio = min(abs(value) / maxMagnitude, 1)
        return max(totalWidth * ratio, 8)
    }
}

private struct PriceTableView: View {
    let plan: LaunchPlan

    var body: some View {
        List {
            Section {
                ForEach(LaunchMath.scenarios(from: plan)) { scenario in
                    HStack(spacing: 12) {
                        VStack(alignment: .leading, spacing: 4) {
                            Text(LaunchMath.formatCurrency(scenario.price))
                                .font(.headline)
                            Text("\(LaunchMath.formatCurrency(scenario.netPerDownload)) net per download")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        VStack(alignment: .trailing, spacing: 4) {
                            Text("\(scenario.breakEvenDownloads)")
                                .font(.headline.monospacedDigit())
                            Text("break-even")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        VStack(alignment: .trailing, spacing: 4) {
                            Text("\(scenario.targetDownloads)")
                                .font(.headline.monospacedDigit())
                            Text("target")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }
                    .padding(.vertical, 4)
                }
            } header: {
                Text("Price ladder")
            } footer: {
                Text("Numbers are planning estimates, not Apple financial reports.")
            }
        }
        .navigationTitle("Prices")
    }
}

private struct StoreCopyView: View {
    let plan: LaunchPlan

    private var launchNote: String {
        """
        Price: \(LaunchMath.formatCurrency(plan.price))
        Net per download: \(LaunchMath.formatCurrency(plan.netPerDownload))
        Break-even downloads: \(plan.breakEvenDownloads)
        3x account goal downloads: \(plan.targetDownloads)
        """
    }

    var body: some View {
        List {
            Section("Launch memo") {
                Text(launchNote)
                    .font(.body.monospaced())
                    .textSelection(.enabled)
                ShareLink(item: launchNote) {
                    Label("Share memo", systemImage: "square.and.arrow.up")
                }
            }

            Section("App Store checklist") {
                ChecklistRow("Choose a paid download tier")
                ChecklistRow("Set category and keywords")
                ChecklistRow("Prepare screenshots with exact numbers")
                ChecklistRow("Keep data collection at none")
                ChecklistRow("Review break-even after first 50 downloads")
            }
        }
        .navigationTitle("Store")
    }
}

private struct MetricTile: View {
    let title: String
    let value: String
    let footnote: String

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title)
                .font(.caption)
                .foregroundStyle(.secondary)
            Text(value)
                .font(.system(.title2, design: .rounded, weight: .bold))
                .minimumScaleFactor(0.65)
                .lineLimit(1)
            Text(footnote)
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(14)
        .background(.background, in: RoundedRectangle(cornerRadius: 8))
        .overlay {
            RoundedRectangle(cornerRadius: 8)
                .stroke(.quaternary)
        }
    }
}

private struct SectionHeader: View {
    let title: String

    init(_ title: String) {
        self.title = title
    }

    var body: some View {
        Text(title)
            .font(.headline)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

private struct LabelRow: View {
    let label: String
    let value: String

    init(_ label: String, value: String) {
        self.label = label
        self.value = value
    }

    var body: some View {
        HStack {
            Text(label)
            Spacer()
            Text(value)
                .foregroundStyle(.secondary)
                .monospacedDigit()
        }
    }
}

private struct ChecklistRow: View {
    let title: String

    init(_ title: String) {
        self.title = title
    }

    var body: some View {
        Label(title, systemImage: "checkmark.circle")
            .foregroundStyle(.primary)
    }
}

#Preview {
    ContentView()
}
