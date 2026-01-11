/*
 * Copyright (c) 2021 by Damien Pellier <Damien.Pellier@imag.fr>.
 *
 * This file is part of PDDL4J library.
 *
 * PDDL4J is free software: you can redistribute it and/or modify * it under the terms of the GNU General Public License
 * as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.
 *
 * PDDL4J is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty
 * of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License * along with PDDL4J.  If not,
 * see <http://www.gnu.org/licenses/>
 */

package fr.uga.pddl4j.examples.asp;

import fr.uga.pddl4j.heuristics.state.StateHeuristic;
import fr.uga.pddl4j.parser.DefaultParsedProblem;
import fr.uga.pddl4j.parser.RequireKey;
import fr.uga.pddl4j.plan.Plan;
import fr.uga.pddl4j.plan.SequentialPlan;
import fr.uga.pddl4j.planners.AbstractPlanner;
import fr.uga.pddl4j.planners.Planner;
import fr.uga.pddl4j.planners.PlannerConfiguration;
// import fr.uga.pddl4j.planners.ProblemNotSupportedException;
import fr.uga.pddl4j.problem.DefaultProblem;
import fr.uga.pddl4j.problem.Problem;
import fr.uga.pddl4j.problem.State;
import fr.uga.pddl4j.problem.operator.Action;
import fr.uga.pddl4j.problem.operator.ConditionalEffect;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import picocli.CommandLine;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * The class implements a Monte Carlo Random Walk planner able to solve ADL problems.
 * This implementation follows the Pure Random Walk algorithm described in the ARVAND paper.
 *
 * @author L. Jacquet
 * @author P. Montanier
 * @version 4.0 - 30.11.2021
 */
@CommandLine.Command(name = "MonteCarlo",
    version = "MonteCarlo 1.0",
    description = "Solves a specified planning problem using Monte Carlo Random Walk strategy.",
    sortOptions = false,
    mixinStandardHelpOptions = true,
    headerHeading = "Usage:%n",
    synopsisHeading = "%n",
    descriptionHeading = "%nDescription:%n%n",
    parameterListHeading = "%nParameters:%n",
    optionListHeading = "%nOptions:%n")
public class MonteCarlo extends AbstractPlanner {

    /**
     * The class logger.
     */
    private static final Logger LOGGER = LogManager.getLogger(MonteCarlo.class.getName());

    /**
     * The HEURISTIC property used for planner configuration.
     */
    public static final String HEURISTIC_SETTING = "HEURISTIC";

    /**
     * The default value of the HEURISTIC property used for planner configuration.
     */
    public static final StateHeuristic.Name DEFAULT_HEURISTIC = StateHeuristic.Name.FAST_FORWARD;

    /**
     * The NUM_WALK property for Monte Carlo configuration.
     */
    public static final String NUM_WALK_SETTING = "NUM_WALK";

    /**
     * The default number of random walks per iteration.
     */
    public static final int DEFAULT_NUM_WALK = 2000;

    /**
     * The LENGTH_WALK property for Monte Carlo configuration.
     */
    public static final String LENGTH_WALK_SETTING = "LENGTH_WALK";

    /**
     * The default length of each random walk.
     */
    public static final int DEFAULT_LENGTH_WALK = 10;

    /**
     * The MAX_STEPS property - maximum steps without improvement before restart.
     */
    public static final String MAX_STEPS_SETTING = "MAX_STEPS";

    /**
     * The default maximum steps without improvement.
     */
    public static final int DEFAULT_MAX_STEPS = 7;

    /**
     * The name of the heuristic used by the planner.
     */
    private StateHeuristic.Name heuristic;

    /**
     * The number of random walks per iteration.
     */
    private int numWalk;

    /**
     * The length of each random walk.
     */
    private int lengthWalk;

    /**
     * Maximum steps without improvement before restart.
     */
    private int maxSteps;

    /**
     * Random number generator.
     */
    private Random random;

    /**
     * Creates a new Monte Carlo Random Walk planner with the default configuration.
     */
    public MonteCarlo() {
        this(MonteCarlo.getDefaultConfiguration());
    }

    /**
     * Creates a new Monte Carlo Random Walk planner with a specified configuration.
     *
     * @param configuration the configuration of the planner.
     */
    public MonteCarlo(final PlannerConfiguration configuration) {
        super();
        this.random = new Random();
        this.setConfiguration(configuration);
    }

    /**
     * Set the name of heuristic used by the planner to solve a planning problem.
     *
     * @param heuristic the name of the heuristic.
     */
    @CommandLine.Option(names = {"-e", "--heuristic"}, defaultValue = "FAST_FORWARD",
        description = "Set the heuristic : AJUSTED_SUM, AJUSTED_SUM2, AJUSTED_SUM2M, COMBO, "
            + "MAX, FAST_FORWARD SET_LEVEL, SUM, SUM_MUTEX (preset: FAST_FORWARD)")
    public void setHeuristic(StateHeuristic.Name heuristic) {
        this.heuristic = heuristic;
    }

    /**
     * Returns the name of the heuristic used by the planner to solve a planning problem.
     *
     * @return the name of the heuristic used by the planner to solve a planning problem.
     */
    public final StateHeuristic.Name getHeuristic() {
        return this.heuristic;
    }

    /**
     * Sets the number of random walks per iteration.
     *
     * @param numWalk the number of random walks.
     */
    @CommandLine.Option(names = {"-nw", "--num-walk"}, defaultValue = "2000",
        paramLabel = "<numWalk>", description = "Set the number of random walks per iteration (preset 2000).")
    public void setNumWalk(final int numWalk) {
        if (numWalk <= 0) {
            throw new IllegalArgumentException("Number of walks must be > 0");
        }
        this.numWalk = numWalk;
    }

    /**
     * Returns the number of random walks per iteration.
     *
     * @return the number of random walks.
     */
    public final int getNumWalk() {
        return this.numWalk;
    }

    /**
     * Sets the length of each random walk.
     *
     * @param lengthWalk the length of random walks.
     */
    @CommandLine.Option(names = {"-lw", "--length-walk"}, defaultValue = "10",
        paramLabel = "<lengthWalk>", description = "Set the length of each random walk (preset 10).")
    public void setLengthWalk(final int lengthWalk) {
        if (lengthWalk <= 0) {
            throw new IllegalArgumentException("Walk length must be > 0");
        }
        this.lengthWalk = lengthWalk;
    }

    /**
     * Returns the length of each random walk.
     *
     * @return the length of random walks.
     */
    public final int getLengthWalk() {
        return this.lengthWalk;
    }

    /**
     * Sets the maximum steps without improvement before restart.
     *
     * @param maxSteps the maximum steps.
     */
    @CommandLine.Option(names = {"-m", "--max-steps"}, defaultValue = "7",
        paramLabel = "<maxSteps>", description = "Set max steps without improvement before restart (preset 7).")
    public void setMaxSteps(final int maxSteps) {
        if (maxSteps <= 0) {
            throw new IllegalArgumentException("Max steps must be > 0");
        }
        this.maxSteps = maxSteps;
    }

    /**
     * Returns the maximum steps without improvement.
     *
     * @return the maximum steps.
     */
    public final int getMaxSteps() {
        return this.maxSteps;
    }

    /**
     * Instantiates the planning problem from a parsed problem.
     *
     * @param problem the problem to instantiate.
     * @return the instantiated planning problem or null if the problem cannot be instantiated.
     */
    @Override
    public Problem instantiate(DefaultParsedProblem problem) {
        final Problem pb = new DefaultProblem(problem);
        pb.instantiate();
        return pb;
    }

    /**
     * Search a solution plan to a specified domain and problem using Monte Carlo Random Walk.
     *
     * @param problem the problem to solve.
     * @return the plan found or null if no plan was found.
     */
    @Override
    public Plan solve(final Problem problem) {
        LOGGER.info("* Starting Monte Carlo Random Walk search\n");
        long startTime = System.currentTimeMillis();
        
        Plan plan = monteCarloRandomWalk(problem);
        
        long searchTime = System.currentTimeMillis() - startTime;
        
        if (plan != null) {
            LOGGER.info("* Monte Carlo Random Walk search succeeded\n");
            this.getStatistics().setTimeToSearch(searchTime);
        } else {
            LOGGER.info("* Monte Carlo Random Walk search failed\n");
        }
        
        return plan;
    }

    /**
     * Implementation of the Pure Random Walk algorithm from ARVAND paper (Algorithm 1 & 2).
     *
     * @param problem the problem to solve.
     * @return the plan found or null if no plan was found.
     */
    private Plan monteCarloRandomWalk(final Problem problem) {
        // Initialize the heuristic
        final StateHeuristic heuristic = StateHeuristic.getInstance(this.getHeuristic(), problem);
        
        // Start from initial state
        State currentState = new State(problem.getInitialState());
        List<Action> solutionPath = new ArrayList<>();
        
        // Track minimum heuristic value seen
        double hmin = heuristic.estimate(currentState, problem.getGoal());
        int counter = 0;
        
        // Timeout in milliseconds
        final long timeout = this.getTimeout() * 1000L;
        final long startTime = System.currentTimeMillis();
        
        // Main search loop (Algorithm 1)
        while (!currentState.satisfy(problem.getGoal())) {
            // Check timeout
            long elapsed = System.currentTimeMillis() - startTime;
            if (elapsed >= timeout) {
                LOGGER.info("Timeout reached");
                return null;
            }
            
            // Check if we need to restart
            if (counter > this.maxSteps || isDeadEnd(currentState, problem)) {
                LOGGER.info("Restarting from initial state (counter: " + counter + ")");
                currentState = new State(problem.getInitialState());
                solutionPath.clear();
                hmin = heuristic.estimate(currentState, problem.getGoal());
                counter = 0;
                continue;
            }
            
            // Perform Monte Carlo Random Walk exploration
            RandomWalkResult result = pureRandomWalk(currentState, problem, heuristic);
            
            if (result == null || result.bestState == null) {
                // No improvement found, increment counter
                counter++;
                continue;
            }
            
            // Check if we found the goal
            if (result.bestState.satisfy(problem.getGoal())) {
                solutionPath.addAll(result.actionSequence);
                currentState = result.bestState;
                break;
            }
            
            // Evaluate the best state found
            double h = heuristic.estimate(result.bestState, problem.getGoal());
            
            if (h < hmin) {
                // Improvement found
                hmin = h;
                counter = 0;
                currentState = result.bestState;
                solutionPath.addAll(result.actionSequence);
                LOGGER.debug("Improvement found: h = " + h);
            } else {
                // No improvement
                counter++;
            }
        }
        
        // Build the final plan
        if (currentState.satisfy(problem.getGoal())) {
            Plan plan = new SequentialPlan();
            for (Action action : solutionPath) {
                plan.add(plan.size(), action);
            }
            return plan;
        }
        
        return null;
    }

    /**
     * Pure Random Walk implementation (Algorithm 2 from ARVAND paper).
     *
     * @param startState the starting state for random walks.
     * @param problem the planning problem.
     * @param heuristic the heuristic function.
     * @return the result containing the best state and action sequence.
     */
    private RandomWalkResult pureRandomWalk(State startState, Problem problem, StateHeuristic heuristic) {
        double hmin = Double.POSITIVE_INFINITY;
        State bestState = null;
        List<Action> bestActionSequence = null;
        
        // Perform NUM_WALK random walks
        for (int i = 0; i < this.numWalk; i++) {
            State currentState = new State(startState);
            List<Action> actionSequence = new ArrayList<>();
            
            // Perform one random walk of LENGTH_WALK steps
            for (int j = 0; j < this.lengthWalk; j++) {
                // Get applicable actions
                List<Action> applicableActions = getApplicableActions(currentState, problem);
                
                // Dead-end: no applicable actions
                if (applicableActions.isEmpty()) {
                    break;
                }
                
                // Select a random action uniformly
                Action selectedAction = applicableActions.get(random.nextInt(applicableActions.size()));
                actionSequence.add(selectedAction);
                
                // Apply the action
                currentState = applyAction(currentState, selectedAction);
                
                // Check if goal is reached
                if (currentState.satisfy(problem.getGoal())) {
                    RandomWalkResult result = new RandomWalkResult();
                    result.bestState = currentState;
                    result.actionSequence = actionSequence;
                    return result;
                }
            }
            
            // Evaluate the end state of this random walk
            double h = heuristic.estimate(currentState, problem.getGoal());
            
            if (h < hmin) {
                hmin = h;
                bestState = currentState;
                bestActionSequence = new ArrayList<>(actionSequence);
            }
        }
        
        // Return the best state found
        if (bestState != null) {
            RandomWalkResult result = new RandomWalkResult();
            result.bestState = bestState;
            result.actionSequence = bestActionSequence;
            return result;
        }
        
        return null;
    }

    /**
     * Gets all applicable actions in the current state.
     *
     * @param state the current state.
     * @param problem the planning problem.
     * @return list of applicable actions.
     */
    private List<Action> getApplicableActions(State state, Problem problem) {
        List<Action> applicable = new ArrayList<>();
        for (Action action : problem.getActions()) {
            if (action.isApplicable(state)) {
                applicable.add(action);
            }
        }
        return applicable;
    }

    /**
     * Applies an action to a state and returns the resulting state.
     *
     * @param state the current state.
     * @param action the action to apply.
     * @return the resulting state.
     */
    private State applyAction(State state, Action action) {
        State newState = new State(state);
        List<ConditionalEffect> effects = action.getConditionalEffects();
        for (ConditionalEffect ce : effects) {
            if (state.satisfy(ce.getCondition())) {
                newState.apply(ce.getEffect());
            }
        }
        return newState;
    }

    /**
     * Checks if the state is a dead-end (no applicable actions).
     *
     * @param state the state to check.
     * @param problem the planning problem.
     * @return true if dead-end, false otherwise.
     */
    private boolean isDeadEnd(State state, Problem problem) {
        for (Action action : problem.getActions()) {
            if (action.isApplicable(state)) {
                return false;
            }
        }
        return true;
    }

    /**
     * Inner class to store the result of a random walk exploration.
     */
    private static class RandomWalkResult {
        State bestState;
        List<Action> actionSequence;
    }

    /**
     * Checks the planner configuration and returns if the configuration is valid.
     *
     * @return <code>true</code> if the configuration is valid <code>false</code> otherwise.
     */
    public boolean hasValidConfiguration() {
        return super.hasValidConfiguration()
            && this.getHeuristic() != null
            && this.getNumWalk() > 0
            && this.getLengthWalk() > 0
            && this.getMaxSteps() > 0;
    }

    /**
     * This method return the default arguments of the planner.
     *
     * @return the default arguments of the planner.
     */
    public static PlannerConfiguration getDefaultConfiguration() {
        PlannerConfiguration config = Planner.getDefaultConfiguration();
        config.setProperty(MonteCarlo.HEURISTIC_SETTING, MonteCarlo.DEFAULT_HEURISTIC.toString());
        config.setProperty(MonteCarlo.NUM_WALK_SETTING, Integer.toString(MonteCarlo.DEFAULT_NUM_WALK));
        config.setProperty(MonteCarlo.LENGTH_WALK_SETTING, Integer.toString(MonteCarlo.DEFAULT_LENGTH_WALK));
        config.setProperty(MonteCarlo.MAX_STEPS_SETTING, Integer.toString(MonteCarlo.DEFAULT_MAX_STEPS));
        return config;
    }

    /**
     * Returns the configuration of the planner.
     *
     * @return the configuration of the planner.
     */
    @Override
    public PlannerConfiguration getConfiguration() {
        final PlannerConfiguration config = super.getConfiguration();
        config.setProperty(MonteCarlo.HEURISTIC_SETTING, this.getHeuristic().toString());
        config.setProperty(MonteCarlo.NUM_WALK_SETTING, Integer.toString(this.getNumWalk()));
        config.setProperty(MonteCarlo.LENGTH_WALK_SETTING, Integer.toString(this.getLengthWalk()));
        config.setProperty(MonteCarlo.MAX_STEPS_SETTING, Integer.toString(this.getMaxSteps()));
        return config;
    }

    /**
     * Sets the configuration of the planner.
     *
     * @param configuration the configuration to set.
     */
    @Override
    public void setConfiguration(final PlannerConfiguration configuration) {
        super.setConfiguration(configuration);
        
        if (configuration.getProperty(MonteCarlo.HEURISTIC_SETTING) == null) {
            this.setHeuristic(MonteCarlo.DEFAULT_HEURISTIC);
        } else {
            this.setHeuristic(StateHeuristic.Name.valueOf(configuration.getProperty(
                MonteCarlo.HEURISTIC_SETTING)));
        }
        
        if (configuration.getProperty(MonteCarlo.NUM_WALK_SETTING) == null) {
            this.setNumWalk(MonteCarlo.DEFAULT_NUM_WALK);
        } else {
            this.setNumWalk(Integer.parseInt(configuration.getProperty(MonteCarlo.NUM_WALK_SETTING)));
        }
        
        if (configuration.getProperty(MonteCarlo.LENGTH_WALK_SETTING) == null) {
            this.setLengthWalk(MonteCarlo.DEFAULT_LENGTH_WALK);
        } else {
            this.setLengthWalk(Integer.parseInt(configuration.getProperty(MonteCarlo.LENGTH_WALK_SETTING)));
        }
        
        if (configuration.getProperty(MonteCarlo.MAX_STEPS_SETTING) == null) {
            this.setMaxSteps(MonteCarlo.DEFAULT_MAX_STEPS);
        } else {
            this.setMaxSteps(Integer.parseInt(configuration.getProperty(MonteCarlo.MAX_STEPS_SETTING)));
        }
    }

    /**
     * The main method of the <code>MonteCarlo</code> planner.
     *
     * @param args the arguments of the command line.
     */
    public static void main(String[] args) {
        try {
            final MonteCarlo planner = new MonteCarlo();
            CommandLine cmd = new CommandLine(planner);
            cmd.execute(args);
        } catch (IllegalArgumentException e) {
            LOGGER.fatal(e.getMessage());
        }
    }

    /**
     * Returns if a specified problem is supported by the planner.
     *
     * @param problem the problem to test.
     * @return <code>true</code> if the problem is supported <code>false</code> otherwise.
     */
    @Override
    public boolean isSupported(Problem problem) {
        return !problem.getRequirements().contains(RequireKey.ACTION_COSTS)
                && !problem.getRequirements().contains(RequireKey.CONSTRAINTS)
                && !problem.getRequirements().contains(RequireKey.CONTINOUS_EFFECTS)
                && !problem.getRequirements().contains(RequireKey.DERIVED_PREDICATES)
                && !problem.getRequirements().contains(RequireKey.DURATIVE_ACTIONS)
                && !problem.getRequirements().contains(RequireKey.DURATION_INEQUALITIES)
                && !problem.getRequirements().contains(RequireKey.FLUENTS)
                && !problem.getRequirements().contains(RequireKey.GOAL_UTILITIES)
                && !problem.getRequirements().contains(RequireKey.METHOD_CONSTRAINTS)
                && !problem.getRequirements().contains(RequireKey.NUMERIC_FLUENTS)
                && !problem.getRequirements().contains(RequireKey.OBJECT_FLUENTS)
                && !problem.getRequirements().contains(RequireKey.PREFERENCES)
                && !problem.getRequirements().contains(RequireKey.TIMED_INITIAL_LITERALS)
                && !problem.getRequirements().contains(RequireKey.HIERARCHY);
    }
}